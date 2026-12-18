/** W-295 -- a policy file at the pre-move address stops the Node reader too, in
 *  Python's words, and BEFORE the PII gate: an un-migrated repo is not a repo
 *  with no redaction policy. `node/foxx.mjs` is run as a process, as a consumer does. */
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const FOXX = fileURLToPath(new URL("../foxx.mjs", import.meta.url));

function run(root, ...args) {
  return spawnSync(process.execPath, [FOXX, ...args], { cwd: root, encoding: "utf8" });
}

function repo() {
  const root = mkdtempSync(join(tmpdir(), "foxx-moved-"));
  writeFileSync(join(root, "foxx.toml"), "");
  mkdirSync(join(root, ".foxx"));
  return root;
}

test("the PII hard stop says the file moved, not that it is missing", () => {
  const root = repo();
  writeFileSync(join(root, ".foxx", "pii.toml"), "");
  const r = run(root, "find", "anything");
  assert.equal(r.status, 1);
  assert.match(r.stderr, /`\.foxx\/pii\.toml` moved to `\.foxx\/config\/pii\.toml`/);
  assert.match(r.stderr, /run `foxx setup`/);
  assert.doesNotMatch(r.stderr, /missing/);
});

test("every file at the old address is named", () => {
  const root = repo();
  for (const name of ["tune", "output"]) writeFileSync(join(root, ".foxx", `${name}.toml`), "");
  const r = run(root, "ask", "anything");
  assert.equal(r.status, 1);
  assert.match(r.stderr, /`\.foxx\/output\.toml` moved to `\.foxx\/config\/output\.toml`, `\.foxx\/tune\.toml` moved to `\.foxx\/config\/tune\.toml`/);
});

test("with the file at the new address the gate is the PII gate again", () => {
  const root = repo();
  const r = run(root, "find", "anything");
  assert.equal(r.status, 1);
  assert.match(r.stderr, /\.foxx\/config\/pii\.toml is missing/);
});
