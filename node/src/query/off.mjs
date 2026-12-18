/** Documents turned off — who is asking, and which documents that hides.
 *  Twin of `src/foxx/off.py`; **owned by
 *  [SR-LAW-15](../../../records/0017_LAW-15-off-means-off.md)** (W-306).
 *
 *  A document listed under `off:` in `.foxx/sources.yaml` stays in the index and
 *  is never shown. `for:` rules are off when the asker's git email matches a
 *  pattern, `unless:` rules when it matches none, a plain rule always; **no git
 *  email fails closed** (`for` does not match, `unless` does). The email is read
 *  with ONE `git config --list --show-origin` call and held in memory only,
 *  re-validated by `stat` on every call (a server notices a changed config file
 *  on its next question) and never cached while a `GIT_CONFIG*` variable is set.
 *  ⚠ Hidden, not locked — anyone can change their git email.
 *
 *  A repository with no `off:` rule never reaches git (gate G0).
 */
import { execFileSync } from "node:child_process";
import { readFileSync, existsSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { isAbsolute, join } from "node:path";
import { fixed } from "../config/constants.mjs";
import { FoxxError } from "../errors.mjs";
import { parseSources, MODE_ALL, MODE_FOR } from "../ingest/sourcelist.mjs";
import { sourcesFile } from "../ingest/gitdir.mjs";

const GIT = fixed("off", "git_argv");
const KEY = fixed("off", "email_key");
const ENV = fixed("off", "env_prefix");
const EXTRA = fixed("off", "extra_files");
const TIMEOUT = fixed("off", "timeout_s");
const ORIGIN = fixed("off", "origin_file");

/** What is off for one asker. `paths` are `/`-bounded prefixes, `urls` exact. */
export class Resolved {
  constructor(email = null, paths = new Set(), urls = new Set(), matched = []) {
    this.email = email;
    this.paths = paths;
    this.urls = urls;
    this.matched = matched; // [[value, mode, patterns], ...] sorted
    Object.freeze(this);
  }
  /** Any document is off. */
  get any() {
    return this.paths.size > 0 || this.urls.size > 0;
  }
  isOff(loc) {
    if (this.urls.has(loc) || this.paths.has(loc)) return true;
    if (this.paths.size === 0) return false;
    let at = loc.lastIndexOf("/");
    while (at > 0) {
      loc = loc.slice(0, at);
      if (this.paths.has(loc)) return true;
      at = loc.lastIndexOf("/");
    }
    return false;
  }
}

export const EMPTY = new Resolved();

// -- the asker ---------------------------------------------------------------

/** root -> {email, fingerprint}. Memory only (SR-LAW-15 decision 10). */
const CACHE = new Map();

export function forget() {
  CACHE.clear();
}

function stat(path) {
  try {
    const st = statSync(path, { bigint: true });
    return `${st.size}:${st.mtimeNs}`;
  } catch {
    return null;
  }
}

function expand(path) {
  return path.startsWith("~") ? join(homedir(), path.slice(1)) : path;
}

function readGit(root) {
  const argv = GIT.map((part) => part.replace("{root}", root));
  let out = "";
  try {
    out = execFileSync(argv[0], argv.slice(1), {
      encoding: "utf8", timeout: TIMEOUT * 1000, stdio: ["ignore", "pipe", "ignore"],
      env: { ...process.env, GIT_TERMINAL_PROMPT: "0" },
    });
  } catch {
    return { email: null, fingerprint: [] };
  }
  let email = null;
  const files = [];
  for (const line of out.split(/\r?\n/)) {
    const tab = line.indexOf("\t");
    const origin = tab < 0 ? line : line.slice(0, tab);
    const rest = tab < 0 ? "" : line.slice(tab + 1);
    if (origin.startsWith(ORIGIN)) {
      let name = origin.slice(ORIGIN.length);
      // git prints the repository's own config relative to where it ran.
      if (!isAbsolute(name)) name = join(root, name);
      if (!files.includes(name)) files.push(name);
    }
    const eq = rest.indexOf("=");
    const key = eq < 0 ? rest : rest.slice(0, eq);
    if (key.toLowerCase() === KEY) {
      const value = (eq < 0 ? "" : rest.slice(eq + 1)).trim().toLowerCase();
      email = value === "" ? null : value; // git's own rule: the last one wins
    }
  }
  const watch = [...new Set([...files, ...EXTRA.map(expand)])].sort();
  return { email, fingerprint: watch.map((p) => [p, stat(p)]) };
}

const fresh = (fingerprint) => fingerprint.every(([p, s]) => stat(p) === s);

/** The asker's git `user.email`, trimmed and lower-cased; `null` when there is none. */
export function askerEmail(root) {
  const held = CACHE.get(root);
  const volatile = Object.keys(process.env).some((n) => n.startsWith(ENV));
  if (held !== undefined && !volatile && fresh(held.fingerprint)) return held.email;
  const read = readGit(root);
  CACHE.set(root, read);
  return read.email;
}

// -- the rules ---------------------------------------------------------------

const GLOBS = new Map();

function glob(pattern) {
  let re = GLOBS.get(pattern);
  if (re === undefined) {
    const body = [...pattern]
      .map((c) => (c === "*" ? ".*" : c === "?" ? "." : c.replace(/[.*+?^${}()|[\]\\\/-]/g, "\\$&")))
      .join("");
    re = new RegExp(`^(?:${body})$`, "is");
    GLOBS.set(pattern, re);
  }
  return re;
}

/** Whole-string glob (`*`, `?`), case-insensitive. No email matches nothing. */
export function matches(email, patterns) {
  return email !== null && patterns.some((p) => glob(p).test(email));
}

function isOff(rule, email) {
  if (rule.mode === MODE_ALL) return true;
  if (rule.mode === MODE_FOR) return matches(email, rule.patterns);
  return !matches(email, rule.patterns); // unless — and no email is "does not match"
}

/** The set of documents off for `email` under `rules` — a pure function. */
export function resolve(rules, email) {
  const paths = new Set();
  const urls = new Set();
  const took = [];
  for (const rule of rules) {
    if (!isOff(rule, email)) continue;
    (rule.url ? urls : paths).add(rule.value);
    took.push([rule.value, rule.mode, rule.patterns]);
  }
  if (took.length === 0) return new Resolved(email);
  took.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0));
  return new Resolved(email, paths, urls, took);
}

/** `rules` resolved for whoever asks from `root`. Reads no email when none needs one. */
export function forRoot(root, rules) {
  if (rules.length === 0) return EMPTY;
  const needs = rules.some((r) => r.mode !== MODE_ALL);
  return resolve(rules, needs ? askerEmail(root) : null);
}

/** What is off for whoever asks from `root`, read from its `.foxx/sources.yaml`.
 *  Tolerant exactly as Python's `for_repo`: no `foxx.toml`, no sources file, or
 *  one that does not parse, is "nothing off". */
export function forRepo(root) {
  try {
    const rel = sourcesFile(root);
    if (rel === null) return EMPTY;
    const path = join(root, rel);
    if (!existsSync(path)) return EMPTY;
    return forRoot(root, parseSources(readFileSync(path, "utf8"), path).off);
  } catch (e) {
    if (e instanceof FoxxError) return EMPTY;
    throw e;
  }
}

/** `payload` with every document turned off removed — twin of `off.prune`. */
export function prune(hidden, payload) {
  if (!hidden.any) return payload;
  const GONE = Symbol("gone");
  const walk = (node) => {
    if (Array.isArray(node)) return node.map(walk).filter((v) => v !== GONE);
    if (node !== null && typeof node === "object") {
      for (const key of ["loc", "id"]) {
        if (typeof node[key] === "string" && hidden.isOff(locOfId(node[key]))) return GONE;
      }
      const out = {};
      for (const [k, v] of Object.entries(node)) {
        const w = walk(v);
        if (w !== GONE) out[k] = w;
      }
      // A wrapper whose only content was an off document goes with it.
      return Object.keys(out).length === 0 && Object.keys(node).length > 0 ? GONE : out;
    }
    if (typeof node === "string" && node !== "" && hidden.isOff(locOfId(node))) return GONE;
    return node;
  };
  const out = walk(payload);
  return out === GONE ? {} : out;
}

/** A document id's location: `file:docs/a.md` -> `docs/a.md`. */
export function locOfId(id) {
  for (const prefix of ["file:", "url:"]) if (id.startsWith(prefix)) return id.slice(prefix.length);
  return id;
}
