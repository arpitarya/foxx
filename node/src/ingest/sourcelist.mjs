/** `.foxx/sources.yaml`, read. Twin of `src/foxx/acquire/sourcesfile.py::parse`.
 *
 * **Owned by [SR-SOURCES](../../../records/0116_sources.md)** (W-294). The one
 * include manifest — `paths:` flag lists and `urls:` entries — read through the
 * foxx YAML subset (`yamlsubset.mjs`).
 *
 * ⚠ **Node needs one fact out of it**: which paths are declared `archived`
 * (the query plane's demotion). It parses the WHOLE file anyway, `urls:`
 * included, and the reason is the one the old `dirs` twin gave:
 * `query/__init__.py::_archived_ranking` catches a refusal and degrades to *no
 * archived paths*, so a Node reader that accepted a file Python refuses — a
 * bad `ttl:` on a URL entry, say — would come back with a **different archived
 * set from the same committed file**. Node never fetches
 * ([SR-NODE-SEARCH](../../../records/0153_node-search.md) decision 3), so a
 * URL entry's attributes are checked and then decide nothing here; the
 * built-in defaults are not resolved.
 *
 * Every refusal text is `constants.toml` (`[sources_messages]`,
 * `[source_attributes]`), the tables the Python reader formats, and
 * `tests/test_sources_yaml_differential.py` holds the two readers to the same
 * outcome in the same words.
 */
import { FoxxError } from "../errors.mjs";
import { cmpCodePoints } from "../compat/pyfloat.mjs";
import { fixed, table } from "../config/constants.mjs";
import { parseYamlSubset } from "./yamlsubset.mjs";

const MESSAGES = table("sources_messages");
const ATTR_TEXTS = table("source_attributes");

const PATHS_KEY = fixed("sources_file", "paths");
const URLS_KEY = fixed("sources_file", "urls");
const INCLUDE = fixed("sources_file", "include");
const PATH_LISTS = fixed("sources_file", "path_lists");
const URL_KEY = fixed("sources_file", "url_key");
// W-306 / SR-LAW-15: the `off` list and the keys of its items. Python's
// `sourcesfile.OFF_*`, one `constants.toml [sources_file]` for both readers.
const OFF_LIST = fixed("sources_file", "off_list");
const OFF_PATH = fixed("sources_file", "off_path");
const OFF_FOR = fixed("sources_file", "off_for");
const OFF_UNLESS = fixed("sources_file", "off_unless");
const OFF_URL = fixed("sources_file", "off_url");
const OFF_URL_FOR = fixed("sources_file", "off_url_for");
const OFF_URL_UNLESS = fixed("sources_file", "off_url_unless");
const ALL_LISTS = [...PATH_LISTS, OFF_LIST];
export const MODE_ALL = fixed("off", "mode_all");
export const MODE_FOR = fixed("off", "mode_for");
export const MODE_UNLESS = fixed("off", "mode_unless");

//: The flag each list sets on its paths; `include` sets none. Python's
//: `sourcelist.PATHS` attribute names, held equal by
//: `tests/test_node_config_parity.py`.
const PATH_FLAGS = PATH_LISTS.filter((name) => name !== INCLUDE);

//: The one decoder name reserved for bytes that are already prose —
//: `sourcelist.PROSE_DECODER`, the `{prose}` in two attribute texts.
const PROSE_DECODER = "prose";

//: A `urls:` entry's closed attribute set, in Python's `URLS.names` order:
//: name, then the legal values (an array) or the typed validator's name, then
//: whether an entry must state it. Held equal to `sourcelist.URLS` by
//: `tests/test_node_config_parity.py`.
const URL_ATTRIBUTES = [
  ["fetch", "fetcher", true],
  ["decoder", "url_decoder", true],
  ["keep", ["true", "false"], false],
  ["ttl", "duration", false],
  ["enrich", ["true", "false"], false],
  ["archived", ["true", "false"], false],
  ["update", ["auto", "never"], false],
];

const REQUIRED_HINTS = {
  fetch: ATTR_TEXTS.fetch_required_hint,
  decoder: ATTR_TEXTS.decoder_required_hint.replace("{prose}", PROSE_DECODER),
};

//: `scheme://` — Python's `sourcelist._SCHEME_RE`.
const SCHEME_RE = /^[a-zA-Z][a-zA-Z0-9+.-]*:\/\//;
//: A fetcher or decoder MODULE STEM — `sourcelist._FETCHER_NAME_RE`.
const MODULE_NAME_RE = /^[a-z0-9][a-z0-9_]*$/;
const DURATION_UNITS = new Set(["s", "m", "h", "d"]);

function format(text, fill) {
  return text.replace(/\{(\w+)\}/g, (_m, name) => String(fill[name]));
}

function fail(name, origin, line, fill = {}) {
  return new FoxxError(`${origin}:${line}: ` + format(MESSAGES[name], fill));
}

function known(names) {
  return names.map((n) => `\`${n}\``).join(", ");
}

function isDuration(raw) {
  const text = raw.trim();
  if (text === "0") return true;
  if (text.length <= 1) return false;
  return DURATION_UNITS.has(text.at(-1)) && /^[0-9]+$/.test(text.slice(0, -1));
}

/** Why `raw` is not a legal value of URL attribute `spec`, or `null`. */
function reject(spec, raw) {
  const [, values] = spec;
  if (Array.isArray(values)) return values.includes(raw) ? null : `is not one of ${values.join(", ")}`;
  if (values === "duration") return isDuration(raw) ? null : ATTR_TEXTS.ttl_help;
  if (values === "fetcher") return MODULE_NAME_RE.test(raw) ? null : ATTR_TEXTS.fetcher_help;
  if (raw === "") return ATTR_TEXTS.url_decoder_empty.replace("{prose}", PROSE_DECODER);
  return MODULE_NAME_RE.test(raw) ? null : ATTR_TEXTS.decoder_help;
}

function pathReason(entry) {
  if (entry.startsWith("/")) return ATTR_TEXTS.path_absolute;
  if (entry.split("/").includes("..")) return ATTR_TEXTS.path_escapes;
  return null;
}

function text(node, what, origin, line) {
  if (node.kind !== "scalar") throw fail("not_text", origin, node.line ?? line, { what });
  return node;
}

function seq(pair, origin) {
  if (pair.value.kind === "null") throw fail("empty", origin, pair.line, { key: pair.key });
  if (pair.value.kind !== "seq") throw fail("not_list", origin, pair.line, { key: pair.key });
  return pair.value;
}

function checkPath(value, origin, line) {
  if (value.startsWith("!")) {
    throw fail("bang", origin, line, { value, rest: value.slice(1).replace(/^\/+/, "") });
  }
  if (SCHEME_RE.test(value)) throw fail("url_in_paths", origin, line, { value });
  const reason = pathReason(value);
  if (reason !== null) throw fail("reason", origin, line, { reason, value });
}

/** The email patterns under `for:` / `unless:` — a non-empty list of text. */
function patterns(item, key, value, origin) {
  const pair = item.pairs.get(key);
  if (pair.value.kind !== "seq" || pair.value.items.length === 0) {
    throw fail("off_patterns", origin, pair.line, { key, value });
  }
  const out = [];
  for (const leaf of pair.value.items) {
    const t = text(leaf, "email pattern", origin, pair.line);
    if (t.text.trim() === "") throw fail("off_pattern", origin, t.line, { key, value });
    out.push(t.text.trim());
  }
  return out;
}

/** One item of `paths: off:` — a bare path, or a `path:` map with a condition. */
function offItem(item, origin, line) {
  if (item.kind === "scalar") return { value: item.text, mode: MODE_ALL, patterns: [], url: false, line: item.line };
  if (item.kind !== "map") throw fail("not_text", origin, item.line ?? line, { what: "path" });
  for (const [name, sub] of item.pairs) {
    if (name !== OFF_PATH && name !== OFF_FOR && name !== OFF_UNLESS) throw fail("off_unknown", origin, sub.line, { key: name });
  }
  if (!item.pairs.has(OFF_PATH)) throw fail("off_no_path", origin, item.line);
  const pathPair = item.pairs.get(OFF_PATH);
  const value = text(pathPair.value, "path", origin, pathPair.line);
  if (item.pairs.has(OFF_FOR) && item.pairs.has(OFF_UNLESS)) throw fail("off_both", origin, item.line, { value: value.text });
  if (item.pairs.has(OFF_FOR)) return { value: value.text, mode: MODE_FOR, patterns: patterns(item, OFF_FOR, value.text, origin), url: false, line: value.line };
  if (item.pairs.has(OFF_UNLESS)) return { value: value.text, mode: MODE_UNLESS, patterns: patterns(item, OFF_UNLESS, value.text, origin), url: false, line: value.line };
  return { value: value.text, mode: MODE_ALL, patterns: [], url: false, line: value.line };
}

function pathEntries(pair, origin) {
  if (pair.value.kind === "null") throw fail("empty", origin, pair.line, { key: pair.key });
  if (pair.value.kind !== "map") throw fail("not_map", origin, pair.line, { key: pair.key });
  const lists = new Map();
  const first = new Map();
  const off = [];
  for (const [name, sub] of pair.value.pairs) {
    if (!ALL_LISTS.includes(name)) {
      throw fail("unknown", origin, sub.line, { key: name, where: ` under \`${PATHS_KEY}\``, known: known(ALL_LISTS) });
    }
    const seen = new Map();
    if (name === OFF_LIST) {
      for (const item of seq(sub, origin).items) {
        const rule = offItem(item, origin, sub.line);
        if (seen.has(rule.value)) throw fail("path_twice", origin, rule.line, { value: rule.value, list: name, first: seen.get(rule.value) });
        seen.set(rule.value, rule.line);
        checkPath(rule.value, origin, rule.line);
        off.push(rule);
        if (!lists.has(rule.value)) lists.set(rule.value, new Set());
        first.set(rule.value, Math.min(first.get(rule.value) ?? rule.line, rule.line));
      }
      continue;
    }
    for (const item of seq(sub, origin).items) {
      const scalar = text(item, "path", origin, sub.line);
      const value = scalar.text;
      if (seen.has(value)) {
        throw fail("path_twice", origin, scalar.line, { value, list: name, first: seen.get(value) });
      }
      seen.set(value, scalar.line);
      checkPath(value, origin, scalar.line);
      if (!lists.has(value)) lists.set(value, new Set());
      lists.get(value).add(name);
      first.set(value, Math.min(first.get(value) ?? scalar.line, scalar.line));
    }
  }
  return {
    entries: [...lists].map(([value, held]) => ({
      value,
      attrs: Object.fromEntries(PATH_FLAGS.map((flag) => [flag, held.has(flag) ? "true" : "false"])),
      lineno: first.get(value),
    })),
    off,
  };
}

/** The `off` / `off_for` / `off_unless` keys of a `urls:` entry, as a rule (or null). */
function urlOff(item, url, origin) {
  const held = [OFF_URL, OFF_URL_FOR, OFF_URL_UNLESS].filter((k) => item.pairs.has(k));
  if (held.length === 0) return null;
  if (item.pairs.has(OFF_URL)) {
    const flag = item.pairs.get(OFF_URL);
    const t = text(flag.value, `\`${OFF_URL}\``, origin, flag.line);
    if (t.text !== "true" && t.text !== "false") throw fail("off_url_bool", origin, t.line, { value: url.text });
    if (held.length > 1) throw fail("off_url_both", origin, item.line, { value: url.text });
    return t.text === "true" ? { value: url.text, mode: MODE_ALL, patterns: [], url: true, line: url.line } : null;
  }
  if (held.length > 1) throw fail("off_url_both", origin, item.line, { value: url.text });
  const key = held[0];
  return {
    value: url.text, mode: key === OFF_URL_FOR ? MODE_FOR : MODE_UNLESS,
    patterns: patterns(item, key, url.text, origin), url: true, line: url.line,
  };
}

function urlEntries(pair, origin) {
  const names = URL_ATTRIBUTES.map(([name]) => name);
  const knownKeys = [URL_KEY, ...names, OFF_URL, OFF_URL_FOR, OFF_URL_UNLESS];
  const seen = new Map();
  const out = [];
  const off = [];
  for (const item of seq(pair, origin).items) {
    if (item.kind !== "map") throw fail("not_map", origin, item.line, { key: `${URLS_KEY}\` entry \`` });
    for (const [name, sub] of item.pairs) {
      if (!knownKeys.includes(name)) {
        throw fail("unknown", origin, sub.line, { key: name, where: ` in a \`${URLS_KEY}\` entry`, known: known(knownKeys) });
      }
    }
    if (!item.pairs.has(URL_KEY)) throw fail("no_url", origin, item.line);
    const urlPair = item.pairs.get(URL_KEY);
    const url = text(urlPair.value, "URL", origin, urlPair.line);
    if (!(url.text.startsWith("http://") || url.text.startsWith("https://"))) {
      throw fail("reason", origin, url.line, { reason: ATTR_TEXTS.url_reason, value: url.text });
    }
    if (seen.has(url.text)) throw fail("url_twice", origin, url.line, { value: url.text, first: seen.get(url.text) });
    seen.set(url.text, url.line);
    const attrs = {};
    for (const spec of URL_ATTRIBUTES) {
      const [name] = spec;
      if (!item.pairs.has(name)) continue;
      const sub = item.pairs.get(name);
      const scalar = text(sub.value, `\`${name}\``, origin, sub.line);
      const fault = reject(spec, scalar.text);
      if (fault !== null) throw fail("attribute", origin, scalar.line, { key: name, value: scalar.text, fault });
      attrs[name] = scalar.text;
    }
    for (const [name, , required] of URL_ATTRIBUTES) {
      if (required && !Object.hasOwn(attrs, name)) {
        throw fail("required", origin, url.line, { value: url.text, key: name, hint: REQUIRED_HINTS[name] });
      }
    }
    const rule = urlOff(item, url, origin);
    if (rule !== null) off.push(rule);
    out.push({ value: url.text, attrs, lineno: url.line });
  }
  return { entries: out, off };
}

const byValue = (a, b) => cmpCodePoints(a.value, b.value);

/** Parse a whole `.foxx/sources.yaml`. `origin` is what an error names.
 *  `{paths, urls}`, each sorted by value by CODE POINT, as Python sorts. A URL
 *  entry's `attrs` are the ones it STATED. */
export function parseSources(source, origin) {
  const root = parseYamlSubset(source, origin);
  if (root === null) return { paths: [], urls: [], off: [] };
  if (root.kind !== "map") throw fail("top", origin, root.line);
  for (const [name, pair] of root.pairs) {
    if (name !== PATHS_KEY && name !== URLS_KEY) {
      throw fail("unknown", origin, pair.line, { key: name, where: "", known: known([PATHS_KEY, URLS_KEY]) });
    }
  }
  const paths = root.pairs.has(PATHS_KEY) ? pathEntries(root.pairs.get(PATHS_KEY), origin) : { entries: [], off: [] };
  const urls = root.pairs.has(URLS_KEY) ? urlEntries(root.pairs.get(URLS_KEY), origin) : { entries: [], off: [] };
  // `off`: paths then URLs, each by code point — Python's `(url, value)` key.
  const off = [...paths.off.sort(byValue), ...urls.off.sort(byValue)];
  return { paths: paths.entries.sort(byValue), urls: urls.entries.sort(byValue), off };
}

/** The refusal while a pre-W-294 list still exists — `sourcesfile.check_legacy`'s text. */
export function legacyMessage(legacy) {
  return format(MESSAGES.legacy, { legacy });
}
