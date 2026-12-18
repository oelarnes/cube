*Reference List Generation*

Set up the environment:

>$ pdm install

One-time setup for the Google Sheet push (skip if already done): create a Google Cloud
service account with the Sheets and Drive APIs enabled, download its JSON key to
`~/.config/cube/service-account.json`, put the sheet's ID in `~/.config/cube/sheet_id`, and share the target sheet with the service
account's email as an Editor.

Then run

>$ ./prepare_cube_uploads.zsh

or

>$ ./prepare_cube_uploads.zsh [CUBE_ENV]

where CUBE_ENV is configured in cube_config.json.

This downloads each configured reference cube from CubeCobra, refreshes the local
Scryfall cache (spells' shared copy, via `spells scryfall`), and generates `ref_lists.csv` and `card_reference.csv` under the
env's cache directory. For the `joel` env, it then pushes both directly into the
Cube Management Google Sheet (`Card Reference` and `Lists` tabs) and writes a fresh
`Update Log` tab summarizing the most recent meaningful change on each reference
cube. See `sheet_update.py` and `cube_changelog.py`.
