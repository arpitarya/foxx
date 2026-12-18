# foxx-decoder-config

Part of [foxx](https://github.com/arpitarya/foxx) (pronounced "fox") — rank your written knowledge
from a small index committed to git; fetch content from the systems that own
it; verify freshness at answer time.

**`foxx-decoder-config` is a foxx decoder package: configuration files — TOML, YAML, INI.** Only `foxx-engine` is mandatory;
everything else is declared per repository in the committed
`.foxx/config/plugins.toml`, pinned to one version and digest, and refused loudly when
it is missing or differs, so two machines on one repository never build
different indexes.

It reads `.toml` `.yaml` `.yml` `.ini` `.cfg` `.properties`. Install it and declare it in `.foxx/config/plugins.toml` --
`foxx setup` proposes it when your sources hold those files -- or foxx does not
read them, and `foxx doctor` says so.

It is released on foxx's own version, together with every other foxx package.
Documentation: <https://github.com/arpitarya/foxx#readme>
