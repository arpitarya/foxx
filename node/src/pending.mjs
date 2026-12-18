/** The pending lane, read. Twin of `src/foxx/pending.py` — **NARROWED**, and
 *  `tests/test_node_twins.py` says so.
 *
 * **Owned by [SR-WORKTREES](../../records/0167_worktrees.md)** (W-307 phase 4,
 * [SR-LAW-16](../../records/0018_LAW-16-a-checkout-answers-for-itself.md)).
 * What other worktrees have changed, in a lane of its own, never inside the
 * results: the asking checkout's ranking is the same with and without it.
 *
 * ⚠ **Node has no worktree register and cannot build a record.** It reads what
 * Python's lane left under `.foxx/runtime/overlay/pending/<key>/`: the manifest
 * and the built records for that worktree's changed files, and `who.json`, which
 * names the worktree (path, branch, label, where lockmaster keeps its change
 * files). Each cache is re-verified exactly as the checkout's own overlay is
 * (`overlay.mjs::compute` — stat, re-hash what moved, compare to this
 * checkout's index) and a cache that does not match is skipped, silently. So
 * Node shows the worktrees Python's last question found, and **a worktree
 * Python has never seen, or a file created in one since, is not shown until a
 * Python question has run.** Stated in SR-WORKTREES, not hidden here.
 *
 * The scoring is Python's, step for step: only a worktree whose changed
 * documents carry a query word is scored, by asking the question again over this
 * checkout's view with that worktree's records laid over it.
 */
import { existsSync, readdirSync, readFileSync, realpathSync } from "node:fs";
import { basename, join } from "node:path";
import { fixed } from "./config/constants.mjs";
import { cmpCodePoints } from "./compat/pyfloat.mjs";
import { compute, current as overlayCurrent } from "./overlay.mjs";
import { runQuery } from "./query/run.mjs";
import { queryTermHashes } from "./query/scan.mjs";
import { identifiersFor } from "./query/identifiers.mjs";
import * as fmt from "./derive/format.mjs";

const WORDS = new RegExp(fixed("pending", "word_pattern_js"), fixed("pending", "word_flags_js"));
const SPLIT = new RegExp(fixed("pending", "split_pattern_js"));

function readJson(path) {
  try {
    return JSON.parse(readFileSync(path, "utf8"));
  } catch {
    return null;
  }
}

/** `str.splitlines()`: no trailing empty line. */
function splitLines(text) {
  const lines = text.split(SPLIT);
  if (lines.length && lines[lines.length - 1] === "") lines.pop();
  return lines;
}

/** `pending._lockmaster`: `{real worktree path: [item, status]}`, the newest change file winning. */
function lockmaster(directory) {
  const found = new Map();
  let names = [];
  try {
    names = readdirSync(directory).filter((n) => n.endsWith(".json")).sort(cmpCodePoints);
  } catch {
    return found;
  }
  for (const name of names) {
    const data = readJson(join(directory, name));
    if (data === null || typeof data.worktree !== "string" || data.item === undefined || data.status === undefined) continue;
    let where;
    try {
      where = realpathSync(data.worktree);
    } catch {
      where = data.worktree;
    }
    const stamp = data.updated || 0;
    if (!found.has(where) || stamp >= found.get(where)[0]) found.set(where, [stamp, data.item, data.status]);
  }
  return new Map([...found].map(([where, [, item, status]]) => [where, [item, status]]));
}

/** `pending._change`: the lines the other copy lacks (`-`) and adds (`+`), a multiset difference,
 *  those naming a query word first. */
function change(root, other, loc, query) {
  const words = new Set((query.toLowerCase().match(WORDS) ?? []).filter((w) => [...w].length >= fixed("pending", "min_word")));
  let theirs;
  try {
    theirs = splitLines(new TextDecoder("utf-8").decode(readFileSync(join(other, loc))));
  } catch {
    return [];
  }
  const mine_path = join(root, loc);
  if (!existsSync(mine_path)) return [fixed("pending", "new_doc")];
  const mine = splitLines(new TextDecoder("utf-8").decode(readFileSync(mine_path)));
  const count = (lines) => lines.reduce((m, l) => m.set(l, (m.get(l) ?? 0) + 1), new Map());
  const changed = [];
  for (const [sign, lines, against] of [["-", mine, count(theirs)], ["+", theirs, count(mine)]]) {
    for (const line of lines) {
      if ((against.get(line) ?? 0) > 0) against.set(line, against.get(line) - 1);
      else changed.push(sign + line);
    }
  }
  const hits = changed.filter((line) => (line.toLowerCase().match(WORDS) ?? []).some((w) => words.has(w)));
  const width = fixed("pending", "max_line_width");
  return (hits.length ? hits : changed).slice(0, fixed("pending", "max_change_lines")).map((l) => [...l].slice(0, width).join(""));
}

/** `pending.lane`: the pending entries for a question already answered as `results`. */
export function lane(root, query, results, { top, tune, expand, scope, related }) {
  const base = join(fmt.runtimeDir(root), fixed("overlay", "dir"), fixed("pending", "dir"));
  let keys = [];
  try {
    keys = readdirSync(base).sort(cmpCodePoints);
  } catch {
    return [];
  }
  const wanted = new Set(queryTermHashes(query, identifiersFor(root)));
  const realRank = new Map(results.map((r, i) => [r.id, i + 1]));
  const own = overlayCurrent(root);

  const changed = [];
  for (const key of keys) {
    const directory = join(base, key);
    const who = readJson(join(directory, fixed("pending", "who")));
    if (who === null || !existsSync(who.root)) continue;
    const ov = compute(who.root, { base: root, directory, deletions: false, quiet: true });
    if (ov !== null && ov.records.size) changed.push([who, ov]);
  }

  // `shas[doc][real path]`: which worktrees changed which file, to what.
  const shas = new Map();
  for (const [who, ov] of changed) {
    for (const [docId, record] of ov.records) {
      if (!shas.has(docId)) shas.set(docId, new Map());
      shas.get(docId).set(who.root, record.sha);
    }
  }

  const entries = [];
  for (const [who, ov] of changed) {
    if (![...ov.records.values()].some((record) => Object.keys(record.terms).some((h) => wanted.has(h)))) continue;
    const view = own !== null ? own.merged(ov) : ov;
    const merged = runQuery(root, query, top, {
      tune, useTune: true, expand, scope, compose: true, related, wantConfidence: false, overlayOverride: view,
    }).results;
    const managed = lockmaster(who.lockmaster);
    merged.forEach((hit, i) => {
      if (!ov.records.has(hit.id)) return;
      const record = ov.records.get(hit.id);
      const clash = [...shas.get(hit.id)]
        .filter(([other, sha]) => other !== who.root && sha !== record.sha)
        .map(([other]) => basename(other))
        .sort(cmpCodePoints);
      const [item, status] = managed.get(who.root) ?? [null, null];
      const replaced = realRank.get(hit.id);
      entries.push({
        doc: hit.id,
        loc: record.loc,
        title: record.title || hit.title,
        label: who.label,
        worktree: basename(who.root),
        branch: who.branch,
        item,
        status,
        rank_if_merged: i + 1,
        replaces: replaced !== undefined ? { rank: replaced, title: results[replaced - 1].title } : null,
        clash,
        change: change(root, who.root, record.loc, query),
      });
    });
  }
  entries.sort((a, b) => a.rank_if_merged - b.rank_if_merged || cmpCodePoints(a.worktree, b.worktree) || cmpCodePoints(a.doc, b.doc));
  return entries.slice(0, fixed("pending", "max_entries"));
}

/** `pending.render`: the lane as text lines — empty when nothing is pending. */
export function render(entries) {
  if (!entries.length) return [];
  const fill = (template, values) => template.replace(/\{(\w+)\}/g, (_, k) => String(values[k]));
  const out = ["", fixed("pending", "heading")];
  for (const e of entries) {
    const replaces = e.replaces
      ? fill(fixed("pending", "replaces_fmt"), { rank: e.replaces.rank, title: e.replaces.title })
      : fixed("pending", "new_fmt");
    const item = e.item ? fill(fixed("pending", "item_fmt"), { item: e.item, status: e.status }) : "";
    const clash = e.clash.length ? fill(fixed("pending", "clash_fmt"), { names: e.clash.join(", ") }) : "";
    const template = e.label === fixed("pending", "label_main") ? fixed("pending", "line_main") : fixed("pending", "line_pending");
    out.push("  " + fill(template, {
      marker: fixed("pending", "marker"), title: e.title, loc: e.loc, label: e.label, worktree: e.worktree,
      item, rank: e.rank_if_merged, replaces, clash,
    }));
    for (const line of e.change) out.push(fill(fixed("pending", "change_fmt"), { line }));
  }
  return out;
}
