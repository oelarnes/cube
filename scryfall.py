import json
import logging
from contextlib import closing

from spells import card_table
from spells import scryfall as spells_scryfall

from scryfall_cfg import OVERRIDES, PREFERRED_SETS
from card import Card


def get_cards(entries):
    """Each entry's Card, by name or (name, set code): a cube wants a card's
    original printing, from the set given if any."""
    rows = []
    for entry in entries:
        name, set_code = entry if isinstance(entry, tuple) else (entry, None)
        row = {'name': OVERRIDES['names'].get(name, name)}
        if set_code:
            row['set_code'] = set_code
        rows.append(row)
    if not rows:
        return []

    table = card_table(rows, set_codes=PREFERRED_SETS, prefer_oldest=True)
    cards = []
    for row, card_json in zip(rows, table['card_json']):
        if card_json is None:
            logging.warning('No match for card name {}'.format(row['name']))
            cards.append(Card({'name': row['name']}))
        else:
            cards.append(Card(json.loads(card_json)))
    return cards


def get_card(name, set=None):
    return get_cards([(name, set)])[0]


def id_to_name():
    """Every printing's Scryfall id, mapped to its card's name."""
    spells_scryfall.ensure()
    with closing(spells_scryfall.connect()) as db:
        return dict(db.execute('select id, name from printings'))
