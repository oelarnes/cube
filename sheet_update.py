"""Push cache/card_reference.csv and cache/ref_lists.csv to the Cube Management sheet.

Writes:
  Card Reference!A2:H<n>  -- name, image_link, color_identity, type, cmc, subtypes, price, sort_order
  Lists!A1:M<n>           -- header row (hyperlink formulas) + one card name per row per ref cube
  Card Reference!K2:K<n>  -- LIVE LIST: static TRUE/FALSE, is the card in Joel's Cube on CubeCobra
  Update Log!A1:C<n>      -- run timestamp + most recent meaningful change per reference cube

Everything else in the sheet (Card Reference columns I onward, the Cube and Summary tabs,
the historical Cube-snapshot columns in Lists past column M) is either a formula or
hand-maintained, and is never touched here.
"""
import csv
import datetime
import json
import os

import gspread

from cube_changelog import build_id_to_name, latest_meaningful_change
from cube_lists import get_cube_name

KEY_PATH = os.path.expanduser('~/.config/cube/service-account.json')
SHEET_ID_PATH = os.path.expanduser('~/.config/cube/sheet_id')

CARD_REFERENCE_COLS = 8   # A:H
LISTS_COLS = 13           # A:M
UPDATE_LOG_TAB = 'Update Log'
LIVE_CUBE_ID = 'joel'
LIVE_LIST_COL = 'K'


def col_letter(n):
    letters = ''
    while n > 0:
        n, rem = divmod(n - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def read_csv_rows(path, delimiter=','):
    with open(path, newline='', encoding='utf8') as f:
        return [row for row in csv.reader(f, delimiter=delimiter) if row]


def main():
    gc = gspread.service_account(filename=KEY_PATH)
    sheet = gc.open_by_key(open(SHEET_ID_PATH).read().strip())

    card_ref_rows = read_csv_rows('cache/card_reference.csv')
    lists_rows = read_csv_rows('cache/ref_lists.csv', delimiter='|')

    print(f'{len(card_ref_rows)} card reference rows, {len(lists_rows)} list rows')

    # --- Card Reference: data only, starting row 2, columns A:H ---
    cr_ws = sheet.worksheet('Card Reference')
    last_col = col_letter(CARD_REFERENCE_COLS)
    clear_end = max(cr_ws.row_count, len(card_ref_rows) + 1)
    cr_ws.batch_clear([f'A2:{last_col}{clear_end}'])
    cr_ws.update(
        range_name=f'A2:{last_col}{len(card_ref_rows) + 1}',
        values=card_ref_rows,
        value_input_option='USER_ENTERED',
    )
    print(f'Card Reference: wrote A2:{last_col}{len(card_ref_rows) + 1}')

    # --- Lists: header row (hyperlink formulas) + data, columns A:M ---
    lists_ws = sheet.worksheet('Lists')
    last_col = col_letter(LISTS_COLS)
    clear_end = max(lists_ws.row_count, len(lists_rows))
    lists_ws.batch_clear([f'A1:{last_col}{clear_end}'])
    lists_ws.update(
        range_name=f'A1:{last_col}{len(lists_rows)}',
        values=lists_rows,
        value_input_option='USER_ENTERED',
    )
    print(f'Lists: wrote A1:{last_col}{len(lists_rows)}')

    # --- LIVE LIST: static TRUE/FALSE copy of the current CubeCobra version of Joel's Cube ---
    live_col = next(i for i, h in enumerate(lists_rows[0]) if f'/cube/overview/{LIVE_CUBE_ID}"' in h)
    live_names = {row[live_col] for row in lists_rows[1:] if row[live_col]}
    live_values = [[row[0] in live_names] for row in card_ref_rows]
    cr_ws.batch_clear([f'{LIVE_LIST_COL}2:{LIVE_LIST_COL}{max(cr_ws.row_count, len(card_ref_rows) + 1)}'])
    cr_ws.update(
        range_name=f'{LIVE_LIST_COL}2:{LIVE_LIST_COL}{len(card_ref_rows) + 1}',
        values=live_values,
        value_input_option='RAW',
    )
    print(f'LIVE LIST: {sum(v[0] for v in live_values)} of {len(live_names)} live cards flagged')

    # --- Update Log: run timestamp + latest meaningful change per reference cube ---
    with open('cube_config.json') as f:
        cube_ids = json.load(f)['joel']['lists']
    with open('cache/scryfall_cards.json') as f:
        scryfall_cards = json.load(f)
    id_to_name = build_id_to_name(scryfall_cards)

    log_rows = [['Cube Reference Update', datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), '']]
    log_rows.append(['Cube', 'Last Change', 'Summary'])

    for cube_id in cube_ids:
        display_name = get_cube_name(cube_id)
        date_ms, summary = latest_meaningful_change(cube_id, id_to_name)
        date_str = (
            datetime.datetime.fromtimestamp(date_ms / 1000).strftime('%Y-%m-%d')
            if date_ms else '-'
        )
        log_rows.append([display_name, date_str, summary])
        print(f'  {display_name}: {date_str}  {summary}')

    if UPDATE_LOG_TAB in [ws.title for ws in sheet.worksheets()]:
        log_ws = sheet.worksheet(UPDATE_LOG_TAB)
        log_ws.clear()
    else:
        log_ws = sheet.add_worksheet(title=UPDATE_LOG_TAB, rows=len(log_rows) + 10, cols=3)

    last_col = col_letter(3)
    log_ws.update(range_name=f'A1:{last_col}{len(log_rows)}', values=log_rows, value_input_option='USER_ENTERED')
    print(f'Update Log: wrote A1:{last_col}{len(log_rows)}')


if __name__ == '__main__':
    main()
