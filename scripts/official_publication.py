"""Publish verified K Dreams cards and odds without a legacy-provider fallback."""
import argparse
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit

from display_json import encode
from frontend import build_frontend, saved_odds
from official_odds import ODDS_PREFIX, blank_feed, refresh, should_collect, stage_feed
from prepare_next_card import can_publish, display_card, scheduled_target
from published_card import git_read, materialize_card, page_date, parse_page, read_published
from rakuten_marks import stage_marks, validate_marks
from render_races import validate
from rider_identities import collect_identities, validate_identities
from update_publication import git, morning_recovery_date, publish_feed, requested_mode
from venues import identity
from keirin_jp_provider import check_url as check_official_url, program_url
from kdreams_identity import enrich_cards
from kdreams_history import enrich_start_flags, fill_missing_results
from rider_details import collect_details, details_from_dataset, stage_details, validate_details
from lineup_refresh import refresh_lineups
from publication_state import card_digest,is_confirmed,read_receipt
from previous_daily import ensure_daily,seed_daily,load_daily,CUTOVER as PREVIOUS_CUTOVER

ROOT = Path(__file__).resolve().parents[1]
JST = ZoneInfo('Asia/Tokyo')
PROVIDER = 'kdreams'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def can_replace(target, now, previous=None, *, migration=False, refresh_card=False):
    """The explicit provider switch may replace today's card, never an archive."""
    today = now.astimezone(JST).date()
    if refresh_card:
        return (today <= target <= today+timedelta(days=1)
                and (previous is None or previous <= target.isoformat()))
    if not migration:
        if target == today and previous is not None and previous < target.isoformat():
            return True
        return can_publish(target, now, previous)
    return (previous == target.isoformat() and today <= target <= today + timedelta(days=1))


def official_card(card, races):
    require(card.get('provider') == PROVIDER
            and all(identity(r['source'])['provider'] == PROVIDER for r in races),
            'Active publication requires actual K Dreams source records')
    return card


def card_fingerprint(card):
    """Compare actual display data, excluding changing observation receipts."""
    volatile={'observed_at','checked_at','fetched_at','start_observed_at'}
    def clean(value):
        if isinstance(value,dict):
            return {k:clean(v) for k,v in value.items() if k not in volatile}
        if isinstance(value,list):return [clean(v) for v in value]
        return value
    data={'date':card['target_date'],'races':parse_page(card['html']),
          'pending':card.get('pending_races', {})}
    for name in ('rakuten-marks.json','rider-details.json'):
        if name in card['assets']:data[name]=json.loads(card['assets'][name])
    return hashlib.sha256(json.dumps(clean(data),sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def reuse_results(dataset,card,races):
    """Keep checked days until a fresh result for that rider and day arrives."""
    def key(race, player, player_id):
        race_id = identity(race['source'])
        return (race_id['code'], race_id['start'], race_id['date'],
                player_id, player['name'], str(player['period']))
    old={key(r,p,p.get('playerId')):p['meetingResults']
         for r in races for p in r['players'] if p.get('playerId') and p.get('meetingResults')}
    used=False
    for race in dataset['races']:
        for p in race['players']:
            previous=old.get(key(race,p,p.get('player_id')), [])
            fresh=p.get('meeting_results', [])
            fresh_days={record['meeting_day'] for record in fresh}
            missing=[record for record in previous if record['meeting_day'] not in fresh_days]
            if missing:
                p['meeting_results']=sorted([*deepcopy(missing), *fresh], key=lambda record: record['meeting_day'])
                used=True
    if used:
        sources=dataset.setdefault('history_sources',[])
        for source in card.get('history_sources',[]):
            if source not in sources:
                sources.append(deepcopy(source))
    return dataset


def build_card(dataset, checked_at, known_dates=()):
    """Construct one card entirely from the newly observed official dataset."""
    require(dataset.get('provider') == PROVIDER, 'Never relabel a legacy dataset')
    target, races, _ = validate(dataset)
    target = target.isoformat()
    require(all(identity(r['source'])['provider'] == PROVIDER for r in races), 'Mixed active card providers')
    observed = {}
    for source in dataset.get('sources', []):
        require(source.get('provider') == PROVIDER, 'Wrong source provenance')
        stamp = datetime.fromisoformat(source['observed_at'])
        require(stamp.tzinfo is not None and stamp <= datetime.now(timezone.utc), 'Invalid source observation time')
        observed[source['url']] = source['observed_at']
    require(all(r['source'] in observed for r in races), 'Card lacks official observation receipts')
    providers={PROVIDER}
    history_sources=dataset.get('history_sources',[])
    for source in history_sources:
        stamp=datetime.fromisoformat(source['observed_at'])
        require(stamp.tzinfo is not None and stamp<=datetime.now(timezone.utc),'Invalid history observation time')
        if source.get('provider')=='keirin.jp':
            check_official_url(source['url'])
            require(urlsplit(source['url']).path!='/pc/json','Never persist public navigation parameters')
        elif source.get('provider')==PROVIDER:
            from kdreams_provider import check_url
            check_url(source['url'])
            require(urlsplit(source['url']).query=='pageType=showResult','Unexpected result flag source')
        else:raise ValueError('Unexpected active history provider')
        providers.add(source['provider'])
    for race in races:
        for player in race['players']:
            source=player.get('identitySource')
            if source:
                require(source.get('provider')=='keirin.jp' and source.get('race_number')==race['race'], 'Wrong registration identity source')
                check_official_url(source['url'])
                require(source['url']==program_url(race['venueCode'],target.replace('-','')),'Registration source date/venue differs')
                require(any(s['provider']==source['provider'] and s['url']==source['url'] and s['observed_at']==source['observed_at'] for s in history_sources),'Registration identity lacks observation receipt')
            for result in player['meetingResults']:
                require(result.get('provider') in ('keirin.jp', PROVIDER),'Unknown prior result provider')
                require(any(s['provider']==result['provider'] and s['url']==result['result_url'] and s['observed_at']==result.get('observed_at') for s in history_sources),'Prior result lacks observation receipt')
                if result.get('start') is not None:
                    flag_url=result.get('start_source_url','')
                    parsed=urlsplit(flag_url)
                    flag_identity=identity(parsed._replace(query='').geturl())
                    require(parsed.query=='pageType=showResult' and flag_identity['provider']==PROVIDER
                            and flag_identity['code']==race['venueCode'] and flag_identity['race']==result['race_number']
                            and flag_identity['date']==result['race_date'].replace('-',''),'S flag source race differs')
                    require(any(s['provider']==PROVIDER and s['url']==flag_url and s['observed_at']==result.get('start_observed_at') for s in history_sources),'S flag lacks observation receipt')
    feed = blank_feed(races, target, checked_at)
    card = display_card(dataset, feed, known_dates)
    marks = {'schema_version': 1, 'provider': PROVIDER, 'target_date': target,
             'checked_at': checked_at, 'races': [
                 {'source_url': r['source'], 'prediction_source_url': r['source'],
                  'observed_at': observed[r['source']],
                  'players': [{'no': p['no'], 'name': p['name'], 'period': p['period'], 'mark': p['mark']}
                              for p in r['players']]} for r in races]}
    validate_marks(marks, races, target)
    # Entry cards do not depend on an available registration provider. Keep
    # verified stable IDs, but never invent one or hide the rest of a race.
    partial_ids = dataset.get('source_policy') == 'kdreams' and target >= '2026-12-31'
    identities = collect_identities(races, target, checked_at,
                                    **({'allow_unidentified': True} if partial_ids else {}))
    for row in identities['races']:
        row['observed_at'] = observed[row['source_url']]
    validate_identities(identities, races, target)
    card['assets']['rakuten-marks.json'] = encode(marks)
    card['assets']['rider-identities.json'] = encode(identities)
    details=details_from_dataset(dataset)
    validate_details(details,races,target)
    card['assets']['rider-details.json']=encode(details)
    card['summary']['source_providers'] = sorted(providers)
    card['summary']['card_first_pipeline'] = 1
    if partial_ids:
        card['summary']['source_policy'] = 'kdreams'
        card['summary']['pending_identities'] = len(dataset.get('pending_identities', []))
        card['registration_bindings'] = dataset.get('registration_bindings', [])
    card['pending_races'] = dataset.get('pending_races', {})
    card['sources'] = dataset.get('sources',[])
    card['history_sources'] = history_sources
    return official_card(card, races), races


def stage_card(card, run_key, output, previous_ref, reader=git_read):
    require(re.fullmatch(r'run-\d+-\d+', run_key), 'Invalid immutable card run key')
    official_card(card, parse_page(card['html']))
    prefix = 'fallback/cards/' + card['target_date'].replace('-', '')
    path = prefix + '/runs/' + run_key + '.json'
    require(reader(previous_ref, path, optional=True) is None, 'Immutable card run already exists')
    payload = encode(card).encode()
    pointer = {'schema_version': 1, 'provider': PROVIDER, 'target_date': card['target_date'],
               'revision': run_key, 'path': path, 'sha256': hashlib.sha256(payload).hexdigest(),
               'checked_at': card['checked_at']}
    destination = Path(output) / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('xb') as handle:
        handle.write(payload)
    (Path(output) / prefix / 'latest.json').write_text(encode(pointer))
    (Path(output) / 'fallback/cards/current.json').write_text(encode(pointer))
    stage_marks(json.loads(card['assets']['rakuten-marks.json']), run_key, output)
    if 'rider-details.json' in card['assets']:
        stage_details(json.loads(card['assets']['rider-details.json']),run_key,output)
    return pointer


def collection_target(args, mode, now, card, target):
    """Decide which date, if any, needs a fresh source read."""
    today = now.astimezone(JST).date()
    collection_date = None
    migration = False
    pipeline_transition = (
        mode == 'publish' and not card['summary'].get('card_first_pipeline') and today.isoformat() <= target
    )
    if mode == 'history':
        collection_date = date.fromisoformat(args.date or target)
    elif mode == 'cards':
        if args.date:
            collection_date = date.fromisoformat(args.date)
        elif args.event == 'schedule':
            collection_date = scheduled_target(now, args.schedule)
        else:
            collection_date = today + timedelta(days=1)
    else:
        recovery = morning_recovery_date(target, now)
        if recovery:
            collection_date = date.fromisoformat(recovery)
        elif pipeline_transition:
            collection_date = date.fromisoformat(target)
        elif card.get('provider') != PROVIDER:
            collection_date = date.fromisoformat(target)
            migration = True
    return collection_date, migration, pipeline_transition


def collect_candidate(ref, collection_date, mode, saved_card, saved_races):
    """Build a checked card and preserve earlier verified results when possible."""
    from kdreams_provider import collect_cards

    dataset = collect_cards(collection_date.isoformat())
    dataset = enrich_cards(dataset)
    dataset['source_policy'] = 'kdreams'
    pending = dataset.get('pending_races', {})
    if pending and saved_card.get('target_date') == dataset['target_date']:
        for old in saved_races:
            if pending.get(old['source']) == []:
                pending[old['source']] = [[p['no'], p['name']] for p in old['players']]
        for source, roster in saved_card.get('pending_races', {}).items():
            if pending.get(source) == []:
                pending[source] = roster
    dataset = reuse_results(dataset, saved_card, saved_races)
    fill_missing_results(dataset, ROOT / 'site')
    names = git('ls-tree', '--name-only', ref + ':fallback/cards').splitlines()
    known_dates = [name for name in names if re.fullmatch(r'\d{8}', name)]
    return build_card(dataset, datetime.now(timezone.utc).isoformat(), known_dates)


def prepare_histories(site, card, races, run_key, mode, today):
    """Prepare optional histories without making the checked card depend on them."""
    target = card['target_date']
    archived = target < today
    history_error = None
    try:
        if target.replace('-', '') >= PREVIOUS_CUTOVER and archived:
            load_daily(site, target, card['html'])
            previous_history = {'changed': False}
        elif mode == 'history':
            previous_history = ensure_daily(card, races, run_key, site, refresh=True, allow_partial=True)
        else:
            previous_history = seed_daily(card, races, run_key, site)
    except Exception as error:
        history_error = type(error).__name__ + ': ' + str(error)[:300]
        previous_history = {'changed': False}
        print('PREVIOUS MEETINGS UNAVAILABLE: publish the checked card first', history_error, flush=True)

    from rider_history import ensure as ensure_shared_history, load_snapshot
    shared_history = None
    try:
        if archived:
            load_snapshot(site, target.replace('-', ''), card['html'])
            shared_history = {'changed': False, 'pending': 0}
        else:
            shared_history = ensure_shared_history(site, card, races, run_key,
                                                   allow_missing_previous=bool(history_error))
    except Exception as error:
        history_error = type(error).__name__ + ': ' + str(error)[:300]
        print('SHARED HISTORY UNAVAILABLE: publish the checked card first', history_error, flush=True)
    return previous_history, shared_history, history_error


def prepare_card_assets(site, card, today, ref, run_key, output):
    """Check published marks, identities and rider details before export."""
    target = card['target_date']
    day = target.replace('-', '')
    current_races = parse_page((site / 'index.html').read_text())
    official_card(card, current_races)
    dated = site / f'line{day}.html'
    marks_path = dated / 'rakuten-marks.json'
    identities_path = dated / 'rider-identities.json'
    details_path = dated / 'rider-details.json'
    marks = validate_marks(json.loads(marks_path.read_text()), current_races, target)
    identities = validate_identities(json.loads(identities_path.read_text()), current_races, target)
    marks_path.write_text(encode(marks))
    identities_path.write_text(encode(identities))
    if details_path.exists():
        validate_details(json.loads(details_path.read_text()), current_races, target)
        return
    require(today <= target, 'Refusing to add new details to an archived card')
    prefix = f'fallback/details/{day}'
    details_raw = git_read(ref, prefix + '/latest.json', optional=True)
    if details_raw:
        details = validate_details(json.loads(details_raw), current_races, target)
    else:
        details = collect_details(current_races, target)
        details_run = f'{prefix}/runs/{run_key}.json'
        require(git_read(ref, details_run, optional=True) is None, 'Immutable details run already exists')
        stage_details(details, run_key, output)
    details_path.write_text(encode(details))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--event', required=True)
    parser.add_argument('--schedule', default='')
    parser.add_argument('--mode', choices=('publish', 'cards', 'odds','preview','history'), default='publish')
    parser.add_argument('--date', default='')
    parser.add_argument('--run-key', required=True)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    repository = os.environ.get('GITHUB_REPOSITORY', 'itaingtr/keirin-lineup2')
    require(repository == 'itaingtr/keirin-lineup2', 'Wrong publication repository')
    require(re.fullmatch(r'run-\d+-\d+', args.run_key), 'Invalid run key')
    mode = requested_mode(args.event, args.schedule, args.mode)
    now = datetime.now(timezone.utc)
    git('config', 'user.name', 'github-actions[bot]')
    git('config', 'user.email', '41898282+github-actions[bot]@users.noreply.github.com')
    git('fetch', 'origin', 'odds-diagnostics')
    ref = git('rev-parse', 'FETCH_HEAD')
    saved = read_published(ref)
    require(saved is not None, 'Verified initial card is missing')
    card, races, target = saved
    preview_requested=mode=='preview'
    if preview_requested:
        from previous_preview import prepare
        prepare(card,races,target,args.run_key,ROOT/'site')
        mode='publish'
    collection_date, migration, pipeline_transition = collection_target(args, mode, now, card, target)
    output = args.work / 'update'
    card_checked = collection_date is not None
    card_changed = False
    card_check_error = None
    if card_checked:
        require(can_replace(collection_date, now, target, migration=migration,refresh_card=mode in ('cards','history') or pipeline_transition),
                'Refusing a past/in-progress card rewrite or date regression')
        try:
            candidate, candidate_races = collect_candidate(ref, collection_date, mode, card, races)
            card_changed = pipeline_transition or card_fingerprint(candidate) != card_fingerprint(card)
        except Exception as error:
            if not ((mode in ('cards','history') or pipeline_transition) and target==collection_date.isoformat()
                    and now.astimezone(JST).date()<=collection_date<=now.astimezone(JST).date()+timedelta(days=1)):raise
            card_check_error=type(error).__name__+': '+str(error)[:300]
            print('CARD CHECK FAILED: retain checked card and update its odds',card_check_error,flush=True)
        if card_changed:
            card,races=candidate,candidate_races
            target = card['target_date']
            stage_card(card, args.run_key, output, ref)
        elif not card_check_error:
            print('CARD CHECK: verified source display is unchanged', target, flush=True)
    official_card(card, races)
    lineups_refreshed=False
    if not card_changed and mode=='publish' and 'data-contest-odds="true"' not in card['html']:
        require(now.astimezone(JST).date().isoformat()<=target,'Refusing to refresh archived lineups')
        card,races=refresh_lineups(card)
        stage_card(card,args.run_key,output,ref)
        lineups_refreshed=True
    previous_history, shared_history, history_error = prepare_histories(
        ROOT / 'site', card, races, args.run_key, mode, now.astimezone(JST).date().isoformat())
    publication_pending = not is_confirmed(read_receipt(ref, git_read), card,
                                           source_commit=git('rev-parse', 'HEAD'))
    publish_pages = (mode == 'publish' or card_changed or publication_pending
                     or previous_history.get('changed', False)
                     or bool(shared_history and shared_history['changed']))
    odds_stats = {}
    odds_feed = saved_odds(ref, target)
    odds_schedule = args.schedule if args.event == 'schedule' and mode == 'odds' else ''
    if (mode in ('cards', 'odds', 'history') and (not args.date or args.date == target)
            and should_collect(target, now, odds_schedule)):
        fresh, odds_stats = refresh(races, odds_feed)
        if odds_stats['observations']:
            run_path = ODDS_PREFIX + '/' + target.replace('-', '') + '/runs/' + args.run_key + '.json'
            require(git_read(ref, run_path, optional=True) is None, 'Immutable odds run already exists')
            stage_feed(fresh, target, args.run_key, output)
            odds_feed = {**fresh, 'target_date': target}
        else:
            print('All K Dreams odds reads failed; previous successful feed is unchanged', flush=True)
    if publish_pages:
        source = (ROOT / 'site/index.html').read_text()
        materialize = (card_changed or lineups_refreshed or source!=card['html'] or page_date(source) != target.replace('-', '')
                       or any(identity(r['source'])['provider'] != PROVIDER for r in parse_page(source)))
        if materialize:
            require(now.astimezone(JST).date().isoformat()<=target,'Refusing to materialize an archived card')
            materialize_card(card, ROOT / 'site')
        prepare_card_assets(ROOT / 'site', card, now.astimezone(JST).date().isoformat(),
                            ref, args.run_key, output)
        # Validate the complete exported page before advancing either shared
        # card pointers or the main branch. A rejected layout keeps both old
        # published records intact.
        report = build_frontend(ROOT, args.work, card, odds_feed, allow_missing_history=bool(history_error))
    else:
        report = {'target_date': target, 'database_writes': 0}
    feed_commit = publish_feed(output, ref, args.work, repository) if (output / 'fallback').exists() else None
    if publish_pages:
        git('add', '--', 'site')
        if git('status', '--porcelain', '--', 'site'):
            message=('Update index2 previous-meetings preview ' if preview_requested else 'Update official public card ')
            git('commit', '-m', message + target + ' [skip ci]')
            git('push', 'origin', 'HEAD:main')
    report.update({'mode': mode, 'publish_pages': publish_pages, 'feed_commit': feed_commit,
                   'source_commit': git('rev-parse', 'HEAD'), 'source_providers': card['summary'].get('source_providers',[PROVIDER]),
                   'provider_migration': migration, 'lineups_refreshed':lineups_refreshed,
                   'card_checked':card_checked,'card_changed':card_changed,
                   'card_check_error':card_check_error,'odds': odds_stats,
                   'publication_pending':publication_pending,'card_sha256':card_digest(card),'run_key':args.run_key,
                   'preview_requested':preview_requested})
    report.update({'previous_history_changed':bool(previous_history and previous_history.get('changed')),
                   'previous_history_error':history_error,'shared_history':shared_history})
    recent_pending = 0
    if not history_error and target >= now.astimezone(JST).date().isoformat():
        from recent_flags import pending as pending_recent_flags
        recent_data = load_daily(ROOT/'site', target, card['html'])
        if recent_data is not None:recent_pending = len(pending_recent_flags(recent_data, ROOT/'site'))
    report['recent_flags_pending_races'] = recent_pending
    (args.work / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as handle:
            handle.write('publish=' + str(publish_pages).lower() + '\n')
            handle.write('card_check_failed='+str(card_check_error is not None).lower()+'\n')
            handle.write('history_refresh='+str(bool(shared_history and shared_history.get('pending'))).lower()+'\n')
            handle.write('recent_flags_refresh='+str(bool(recent_pending)).lower()+'\n')
            handle.write('card_history_refresh='+str(bool(card_checked and not card_check_error and mode!='history')).lower()+'\n')
            handle.write('target_date='+target+'\n')
    print('OFFICIAL PUBLIC UPDATE READY', json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
