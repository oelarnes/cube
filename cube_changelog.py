"""Find each reference cube's most recent *meaningful* card-pool change on CubeCobra.

CubeCobra's per-cube history (POST /public/cube/history/<id>) includes cosmetic
edits (ownership status, foil/finish, tags) alongside real adds/removes/swaps.
This walks back through recent history entries to find the newest one that
actually changed the card pool, skipping cosmetic-only edits.
"""
import json
import re

import requests

HEADERS = {
    'User-Agent': 'JoelCubeTools/1.0 (personal cube management; oelarnes@gmail.com)',
    'Accept': 'application/json',
}
HISTORY_URL = 'https://cubecobra.com/public/cube/history/{}'
CHANGELOG_URL = 'https://cubecobra.com/cube/changelog/{}/{}'

MAX_HISTORY_CHECKS = 8
MAX_NAMES_SHOWN = 3


def build_id_to_name(scryfall_cards):
    return {c['id']: c['name'] for c in scryfall_cards if 'id' in c}


def _card_name(card_obj, id_to_name):
    return card_obj.get('name') or id_to_name.get(card_obj.get('cardID'), '(unknown card)')


def _fetch_history(cube_id):
    resp = requests.post(HISTORY_URL.format(cube_id), headers=HEADERS, json={}, timeout=15)
    resp.raise_for_status()
    return resp.json().get('posts', [])


def _fetch_mainboard_diff(cube_id, changelog_id):
    resp = requests.get(CHANGELOG_URL.format(cube_id, changelog_id), headers=HEADERS, timeout=15)
    resp.raise_for_status()
    html = resp.text

    match = re.search(r'reactProps = (\{.*?\});</script>', html, re.S)
    if not match:
        return None

    data = json.loads(match.group(1))
    changelog = data.get('changelog', {}).get('changelog', {})
    return changelog.get('mainboard')


def _is_meaningful(mainboard):
    if not mainboard:
        return False
    if mainboard.get('adds') or mainboard.get('removes') or mainboard.get('swaps'):
        return True
    for edit in mainboard.get('edits', []):
        if edit.get('oldCard', {}).get('cardID') != edit.get('newCard', {}).get('cardID'):
            return True
    return False


def _names(cards, id_to_name):
    names = [_card_name(c, id_to_name) for c in cards]
    if len(names) > MAX_NAMES_SHOWN:
        shown = ', '.join(names[:MAX_NAMES_SHOWN])
        return f'{shown} (+{len(names) - MAX_NAMES_SHOWN} more)'
    return ', '.join(names)


def summarize_mainboard(mainboard, id_to_name):
    parts = []

    if mainboard.get('adds'):
        added_cards = [a.get('newCard', a) for a in mainboard['adds']]
        parts.append(f"Added: {_names(added_cards, id_to_name)}")
    if mainboard.get('removes'):
        removed_cards = [r.get('oldCard', r) for r in mainboard['removes']]
        parts.append(f"Removed: {_names(removed_cards, id_to_name)}")
    if mainboard.get('swaps'):
        swaps = mainboard['swaps']
        shown = swaps[:MAX_NAMES_SHOWN]
        swap_strs = [
            f"{_card_name(s['oldCard'], id_to_name)} -> {_card_name(s['card'], id_to_name)}"
            for s in shown
        ]
        extra = f' (+{len(swaps) - MAX_NAMES_SHOWN} more)' if len(swaps) > MAX_NAMES_SHOWN else ''
        parts.append(f"Swapped: {'; '.join(swap_strs)}{extra}")

    real_edits = [
        e for e in mainboard.get('edits', [])
        if e.get('oldCard', {}).get('cardID') != e.get('newCard', {}).get('cardID')
    ]
    if real_edits:
        parts.append(f"Edited: {_names([e['newCard'] for e in real_edits], id_to_name)}")

    return '; '.join(parts) if parts else 'no card changes'


def latest_meaningful_change(cube_id, id_to_name, max_checks=MAX_HISTORY_CHECKS):
    """Returns (date_ms, summary) for the newest meaningful history entry, or (None, reason)."""
    try:
        posts = _fetch_history(cube_id)
    except Exception as e:
        return None, f'history fetch failed: {e}'

    if not posts:
        return None, 'no recorded history'

    for post in posts[:max_checks]:
        try:
            mainboard = _fetch_mainboard_diff(cube_id, post['id'])
        except Exception:
            continue
        if _is_meaningful(mainboard):
            return post['date'], summarize_mainboard(mainboard, id_to_name)

    return None, f'no card-pool change in last {max_checks} history entries'
