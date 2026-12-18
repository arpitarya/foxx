"""`foxx_decoder_office` — the foxx-decoder-office package (W-289, SR-PLUGINS).

One foxx decoder module per format it reads: `foxx_decoder_office.docx`, `foxx_decoder_office.pptx`. Each is the
decoder protocol of SR-DECODE — `EXTENSIONS`, `VERSION`, `USES` and
`decode(raw, rel_path)` — moved here unchanged from `src/foxx/decode/` in
W-289 phase 2.

**foxx loads a module from here only when `.foxx/config/plugins.toml` declares this
package**, after verifying its version and digest (SR-PLUGINS P3, P4), by its
fixed import name (P7). A same-named file in `.foxx/decoders/` overrides it
(P8). This file runs nothing: importing the package imports no decoder.
"""
