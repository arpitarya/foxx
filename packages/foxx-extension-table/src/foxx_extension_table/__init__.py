"""`foxx_extension_table` — the foxx-extension-table package (W-289, SR-PLUGINS).

The `table` decoder extension — `foxx_extension_table.table`, the one emitter every table
format becomes Markdown through (SR-TABULAR). Moved here unchanged from
`src/foxx/decode/ext/table.py` in W-289 phase 2.

**Never declared directly**: it arrives as a dependency of the decoder packages
that call it, and `.foxx/config/plugins.toml` pins it as one more row. Its `VERSION` is
still `constants.toml [extensions.table] version` and still rides in the reuse
key of every decoder whose `USES` names `table` (SR-DECODE decision 24).
"""
