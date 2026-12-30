"""Bind saved registrations to K Dreams cards without an official-site read.

A missing registration must not remove an otherwise verified entry card. Unknown
riders keep their complete source row and have no player_id; callers must leave
registration-dependent comments/history unavailable for those riders.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
from kdreams_provider import compact, require
from render_races import validate
from rider_history import read_index, read_player
from venues import identity

ROOT = Path(__file__).resolve().parents[1]


def _key(player):
    return compact(player['name']), int(player['period'])


def saved_riders(site=ROOT / 'site', registrations=None):
    """Read checked local identities, retaining ambiguity instead of guessing.

    Additional registration rows are reviewed source records, never search-name
    guesses. Their source URL must identify the same published registration.
    No profile requests, cookies, or official-site connections are made here.
    """
    known = {}

    def add(player):
        identifier = player['player_id']
        require(isinstance(identifier, str) and re.fullmatch(r'\d{6}', identifier),
                'Invalid checked rider registration')
        key = _key(player)
        if key not in known:
            known[key] = identifier
        elif known[key] != identifier:
            known[key] = None

    for identifier, entry in read_index(site)['players'].items():
        require(entry.get('player_id') == identifier, 'Checked registration catalogue differs')
        add(read_player(site, entry))

    if registrations is None:
        path = ROOT / 'scripts/verified_registrations.json'
        registrations = json.loads(path.read_text()) if path.exists() else []
    for row in registrations:
        identifier = row['player_id']
        require(isinstance(identifier, str) and re.fullmatch(r'\d{6}', identifier),
                'Invalid reviewed rider registration')
        source = row.get('source', '')
        official = 'https://www.keirin.jp/pc/racerprofile?snum=' + identifier
        chariloto = 'https://www.chariloto.com/keirin_athletes/' + str(int(identifier))
        require(source in (official, chariloto), 'Reviewed registration source differs')
        add(row)

    # One registration cannot represent two different name/period identities.
    reverse = {}
    for key, identifier in known.items():
        if identifier:
            reverse.setdefault(identifier, []).append(key)
    for keys in reverse.values():
        if len(keys) > 1:
            for key in keys:
                known[key] = None
    return known


def enrich_cards(dataset, *, site=ROOT / 'site', known=None):
    """Keep every valid K Dreams race, with real IDs only where established."""
    require(dataset.get('provider') == 'kdreams', 'Registration binding requires K Dreams cards')
    known = saved_riders(site) if known is None else known
    result = deepcopy(dataset)
    candidates, owners = [], {}

    def registration(value):
        return isinstance(value, str) and re.fullmatch(r'\d{6}', value) is not None

    # Resolve the whole date before assigning any ID. If two source rows name
    # the same registration, neither may win merely by appearing first.
    for race in result['races']:
        source = race['source']
        require(identity(source)['provider'] == 'kdreams', 'Mixed registration sources')
        for player in race['players']:
            explicit = player.get('player_id')
            cached = known.get(_key(player))
            ids = {value for value in (explicit, cached) if registration(value)}
            reason = None
            if explicit is not None and not registration(explicit):
                reason = 'invalid_public_registration'
            elif cached is not None and not registration(cached):
                reason = 'invalid_checked_registration'
            elif explicit and cached and explicit != cached:
                reason = 'registration_conflict'
            elif not ids:
                reason = 'registration_unavailable'
            candidate = {'source': source, 'player': player, 'ids': ids,
                         'identifier': explicit or cached, 'explicit': bool(explicit), 'reason': reason}
            candidates.append(candidate)
            for identifier in ids:
                owners.setdefault(identifier, []).append(candidate)
    for rows in owners.values():
        if len(rows) > 1:
            for row in rows:
                row['reason'] = 'duplicate_registration'

    pending, bindings = [], []
    for row in candidates:
        player, source = row['player'], row['source']
        if row['reason']:
            # This binder is for fresh core cards. A disputed ID must never
            # silently detach already checked history or let a later reader
            # recover that same disputed ID from its historical records.
            require(not player.get('meeting_results'),
                    'Cannot unbind registration from checked meeting history')
            player.pop('player_id', None)
            player.pop('identity_source', None)
            player['identity_pending'] = True
            pending.append({'source_url': source, 'no': player['no'],
                            'name': player['name'], 'period': player['period'],
                            'reason': row['reason']})
        else:
            identifier = row['identifier']
            player['player_id'] = identifier
            player.pop('identity_pending', None)
            bindings.append({'source_url': source, 'no': player['no'],
                             'name': player['name'], 'period': player['period'],
                             'player_id': identifier,
                             'basis': 'kdreams_public_id' if row['explicit'] else 'checked_registration'})
    result['registration_bindings'] = bindings
    result['pending_identities'] = pending
    validate(result)
    return result
