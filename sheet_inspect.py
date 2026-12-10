import os
import gspread

KEY_PATH = os.path.expanduser('~/.config/cube/service-account.json')
SHEET_ID_PATH = os.path.expanduser('~/.config/cube/sheet_id')


def main():
    gc = gspread.service_account(filename=KEY_PATH)
    sheet = gc.open_by_key(open(SHEET_ID_PATH).read().strip())

    print(f'Opened: {sheet.title}')
    print(f'{len(sheet.worksheets())} tabs:\n')

    for ws in sheet.worksheets():
        print(f'  "{ws.title}"  ({ws.row_count} rows x {ws.col_count} cols)')

    for tab in ['Card Reference', 'Lists', 'Cube', 'Summary']:
        ws = sheet.worksheet(tab)
        rows = ws.get('A1:AH5')
        print(f'\n--- {tab}: first 5 rows ---')
        for row in rows:
            print(row)

    print('\n=== formula check (are these computed or pasted?) ===')
    cr = sheet.worksheet('Card Reference')
    for cell in ['A2', 'I2', 'J2', 'K2', 'L2']:
        val = cr.get(cell, value_render_option='FORMULA')
        print(f'Card Reference!{cell}: {val}')

    cube_ws = sheet.worksheet('Cube')
    for cell in ['A2', 'F2', 'G2', 'H2']:
        val = cube_ws.get(cell, value_render_option='FORMULA')
        print(f'Cube!{cell}: {val}')

    summ = sheet.worksheet('Summary')
    for cell in ['B2', 'E2']:
        val = summ.get(cell, value_render_option='FORMULA')
        print(f'Summary!{cell}: {val}')

    print('\n=== header row check ===')
    print('Card Reference!L1 (formula):', cr.get('L1', value_render_option='FORMULA'))
    print('Lists!A1 (formula):', sheet.worksheet('Lists').get('A1', value_render_option='FORMULA'))
    print('Card Reference row count:', cr.row_count, '| col count:', cr.col_count)
    print('Lists row count:', sheet.worksheet('Lists').row_count)


if __name__ == '__main__':
    main()
