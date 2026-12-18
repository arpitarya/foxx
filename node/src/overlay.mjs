/** The freshness overlay, read. Twin of `src/foxx/overlay.py` — **NARROWED**, and
 *  `tests/test_node_twins.py` says so.
 *
 * **Owned by [SR-WORKTREES](../../records/0167_worktrees.md)** (W-307 phase 3,
 * [SR-LAW-16](../../records/0018_LAW-16-a-checkout-answers-for-itself.md)). A
 * checkout's own edits win in its own questions: the committed index describes
 * the last commit, the working tree holds the copy being edited.
 *
 * ⚠ **Node reads an overlay; it cannot build one.** Building a record is
 * extraction — Python's `ingest` — and Node does not ingest. What crosses is
 * the half that decides *which files differ*: the stat manifest Python last
 * wrote (`.foxx/runtime/overlay/manifest.json`) names every candidate file, and
 * this module re-stats each, re-hashes the ones whose size or mtime moved (the
 * hash decides, the clock only chooses), and compares them to the hashes the
 * committed shards hold. That gives the same `changed` / `deleted` set Python
 * computes **for the files Python last saw**. Then:
 *
 * - the cache (`built.json`) names the state it was built for; **when it
 *   matches**, Node folds its records in through the one scan loop, exactly as
 *   Python does, so both readers rank the edited tree identically;
 * - **when it does not** — a file was edited since Python last ran — Node says
 *   so on stderr and answers from the committed index. It never guesses a
 *   record.
 *
 * A file created since Python's last walk is not in the manifest and is not seen
 * until a Python question has run. Stated in SR-WORKTREES, not hidden here.
 *
 * Nothing is written: the manifest and the cache are Python's.
 */
import { readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { blake2bHex } from "./hash/blake2b.mjs";
import { fixed } from "./config/constants.mjs";
import { cmpCodePoints } from "./compat/pyfloat.mjs";
import { iterShardPaths, rawRecordLines, sectionOrdinal } from "./store/reader.mjs";
import { contentSha } from "./store/format.mjs";
import * as fmt from "./derive/format.mjs";

const OVERLAY_DIR = fixed("overlay", "dir");
const MANIFEST = fixed("overlay", "manifest");
const BUILT = fixed("overlay", "built");
const FILE_PREFIX = fixed("overlay", "file_prefix");
const DIGEST_BYTES = fixed("overlay", "digest_bytes");
const UNBUILT = fixed("overlay", "unbuilt");

//: `overlay.py::_ID_RE` / `_SHA_RE`, over a latin1 view of the bytes.
const ID_RE = /"id":"((?:[^"\\]|\\.)*)"/;
const SHA_RE = /"sha":"([0-9a-f]+)"/;

/** A JSON string read off a latin1 view of UTF-8 bytes. */
function unquote(raw) {
  const utf8 = Buffer.from(raw, "latin1").toString("utf8");
  return utf8.includes("\\") ? JSON.parse(`"${utf8}"`) : utf8;
}

export class Overlay {
  /** `records`: id -> record. `sections`: id -> section records. `hidden`: ids whose
   *  committed record is replaced or deleted. `lines`: canonical lines as Buffers, id order. */
  constructor(records, sections, hidden, lines) {
    this.records = records;
    this.sections = sections;
    this.hidden = hidden;
    this.lines = lines;
    this._text = new Map([...records.keys()].map((id, i) => [id, lines[i].toString("utf8")]));
  }

  /** `Overlay.merged`: this overlay with `other` laid over it — the pending lane's "if it merged" view. */
  merged(other) {
    const text = new Map([...this._text, ...other._text]);
    const ids = [...text.keys()].sort(cmpCodePoints);
    return new Overlay(
      new Map(ids.map((id) => [id, JSON.parse(text.get(id))])),
      new Map([...this.sections, ...other.sections]),
      new Set([...this.hidden, ...other.hidden]),
      ids.map((id) => Buffer.from(text.get(id), "utf8")),
    );
  }

  /** A fresh copy of one overlay record (a candidate is mutated by the anchor fold). */
  copyOf(docId) {
    return this._text.has(docId) ? JSON.parse(this._text.get(docId)) : null;
  }

  /** The record this checkout's question sees for `docId`: the overlay's own, `null` when
   *  the document is deleted here, and `undefined` when the committed one stands. */
  record(docId) {
    if (this.records.has(docId)) return this.copyOf(docId);
    return this.hidden.has(docId) ? null : undefined;
  }

  /** The committed line (a latin1 view) is replaced or deleted here. */
  hides(latin1Text) {
    const m = ID_RE.exec(latin1Text);
    return m !== null && this.hidden.has(unquote(m[1]));
  }

  /** `Overlay.secs`: the `secs` the committed plane would give an overlay document. */
  secs(docId, queryHashes) {
    const out = [];
    for (const section of this.sections.get(docId) ?? []) {
      const terms = {};
      for (const h of queryHashes) if (h in section.terms) terms[h] = section.terms[h];
      if (Object.keys(terms).length) out.push([sectionOrdinal(section.id), [...section.flen], terms]);
    }
    return out.sort((a, b) => a[0] - b[0]);
  }
}

function readJson(path) {
  try {
    return JSON.parse(readFileSync(path, "utf8"));
  } catch {
    return null;
  }
}

/** `_index_signature`: size and mtime of every shard, hashed. */
function indexSignature(root) {
  let text = "";
  for (const path of iterShardPaths(root)) {
    const st = statSync(path, { bigint: true });
    text += `${path.slice(path.lastIndexOf("/") + 1)}:${st.size}:${st.mtimeNs};`;
  }
  return blake2bHex(Buffer.from(text, "utf8"), DIGEST_BYTES);
}

/** `_index_facts`: `{loc: sha}` of the committed `file:` records, read off the raw bytes. */
function indexShas(root) {
  const shas = new Map();
  for (const path of iterShardPaths(root)) {
    for (const line of rawRecordLines(path)[1]) {
      const text = line.toString("latin1");
      const m = ID_RE.exec(text);
      if (m === null) continue;
      const docId = unquote(m[1]);
      if (!docId.startsWith(FILE_PREFIX)) continue;
      const s = SHA_RE.exec(text);
      if (s !== null) shas.set(docId.slice(FILE_PREFIX.length), s[1]);
    }
  }
  return shas;
}

/** `gitdir.skip_reason`, narrowed to the byte tests: empty, binary, non-UTF-8 ("" = refused). */
function shaOf(bytes) {
  if (bytes.length === 0 || bytes.includes(0)) return "";
  try {
    new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    return "";
  }
  return contentSha(bytes);
}

function stateOf(signature, changed, live, deleted) {
  const text = [signature, ...changed.map((rel) => `${rel}\t${live.get(rel)}`), "--", ...deleted].join("\n");
  return blake2bHex(Buffer.from(text, "utf8"), DIGEST_BYTES);
}

/** The overlay for a question asked from `root`, or `null` — no edit, no manifest,
 *  or an edit Python has not built a record for (said on stderr). */
export function current(root) {
  return compute(root, { base: root, directory: join(fmt.runtimeDir(root), OVERLAY_DIR), deletions: true, quiet: false });
}

/** `overlay.py::compute`: `root`'s files against `base`'s committed index, read from the
 *  manifest and cache Python wrote into `directory`. `root !== base` is ANOTHER worktree
 *  (the pending lane, W-307 phase 4): a file it lacks is not a change it made
 *  (`deletions: false`), and an unbuilt cache is silent — the lane just is not there. */
export function compute(root, { base, directory, deletions, quiet }) {
  const manifest = readJson(join(directory, MANIFEST));
  if (manifest === null) return null;
  const signature = indexSignature(base);
  const shas = manifest.index_sig === signature
    ? new Map(Object.entries(manifest.index_shas))
    : indexShas(base);

  const live = new Map();
  for (const [rel, [size, mtime, sha]] of Object.entries(manifest.files)) {
    let st;
    try {
      st = statSync(join(root, rel), { bigint: true });
    } catch {
      continue;
    }
    if (String(st.size) === String(size) && String(st.mtimeNs) === mtime) {
      if (sha) live.set(rel, sha);
      continue;
    }
    let bytes;
    try {
      bytes = readFileSync(join(root, rel));
    } catch {
      continue;
    }
    const moved = shaOf(bytes);
    if (moved) live.set(rel, moved);
  }
  const changed = [...live.keys()].filter((rel) => shas.get(rel) !== live.get(rel)).sort(cmpCodePoints);
  const deleted = deletions ? [...shas.keys()].filter((rel) => !live.has(rel)).sort(cmpCodePoints) : [];
  if (!changed.length && !deleted.length) return null;

  const built = readJson(join(directory, BUILT));
  if (built === null || built.state !== stateOf(signature, changed, live, deleted)) {
    if (!quiet) process.stderr.write(UNBUILT.replace("{count}", String(changed.length + deleted.length)) + "\n");
    return null;
  }
  const ids = Object.keys(built.lines).sort(cmpCodePoints);
  return new Overlay(
    new Map(ids.map((id) => [id, JSON.parse(built.lines[id])])),
    new Map(Object.entries(built.sections)),
    new Set(built.hidden),
    ids.map((id) => Buffer.from(built.lines[id], "utf8")),
  );
}
