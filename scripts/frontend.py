"""Render checked snapshots without fetching race sources or modifying site/."""
import argparse
import json
from pathlib import Path
import subprocess

from display_json import encode
from export_pages import export
from official_odds import ODDS_PREFIX, PROVIDER, require
from publication_state import artifact_digest, card_digest
from published_card import git_read, read_published


def saved_odds(ref, target):
    raw = git_read(ref, ODDS_PREFIX + '/' + target.replace('-', '') + '/latest.json', optional=True)
    if raw is None:
        return None
    feed = json.loads(raw)
    require(feed.get('provider') == PROVIDER and feed.get('target_date') == target,
            'Saved official feed date/provider differs')
    return feed


def build_frontend(root, work, card, odds_feed, *, allow_missing_history=False):
    """Both the collection pipeline and the standalone release use this renderer."""
    site, output = root / 'site', root / 'public'
    report = export(site, output, allow_missing_current_history=allow_missing_history)
    if report['target_date'] != card['target_date']:
        raise ValueError('Export date differs from checked snapshot')
    local_odds = work / 'display-odds.json'
    local_odds.write_text(encode(odds_feed) if odds_feed else card['assets']['odds.json'])
    report.update(local_odds_file=str(local_odds), artifact_sha256=artifact_digest(output))
    return report


def release(root, work, ref, run_key):
    card, _, target = read_published(ref)
    if (root / 'site/index.html').read_text() != card['html']:
        raise ValueError('Saved data advanced. Publish the checked card before updating the frontend.')
    work.mkdir(parents=True, exist_ok=True)
    report = build_frontend(root, work, card, saved_odds(ref, target), allow_missing_history=True)
    report.update(mode='frontend', publish_pages=True, card_sha256=card_digest(card),
                  source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
                  run_key=run_key)
    (work / 'report.json').write_text(encode(report))
    print('FRONTEND READY', target, report['races'], report['riders'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--ref', required=True)
    parser.add_argument('--run-key', required=True)
    args = parser.parse_args()
    release(Path(__file__).resolve().parents[1], args.work, args.ref, args.run_key)
