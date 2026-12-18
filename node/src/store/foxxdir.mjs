/** `.foxx/` — the directory every derived plane nests under.
 *  Twin of `src/foxx/store/foxxdir.py`, narrowed to `foxx_dir` (W-242 Tier 2).
 *
 * Node writes one derived directory, `runtime/`, and only from `foxx build`.
 * Creating and tagging it is `cachedir.mjs`'s
 * ([SR-CACHEDIR-TAG](../../../records/0121_cachedir-tag.md), W-261); this
 * file keeps the one path both it and the lock need.
 */
import { join } from "node:path";
import { fixed } from "../config/constants.mjs";

const FOXXDIR = fixed("foxxdir", "dir");

export function foxxDir(root) { return join(root, FOXXDIR); }
