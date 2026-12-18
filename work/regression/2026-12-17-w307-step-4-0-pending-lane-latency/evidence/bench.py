#!/usr/bin/env python3
"""W-307 step 4.0 — what does it cost to learn what six OTHER worktrees changed?

Builds a synthetic repository (2 500 Markdown files in 300 folders, ~2 KB
each) with six linked worktrees — two with uncommitted edits, one with a new
file, one with a committed edit — then times, on a WARM question, the ways of
finding a worktree's changed files. Median of 7 runs after one warm-up.

    python3 bench.py <empty scratch directory>

Methods (per question, six worktrees):
  A   stat every file in each worktree, sequentially, the directory walk cached
      (what the phase 3 manifest does; changed = size or mtime moved)
  A2  the same, with a fresh `os.scandir` walk every question (no walk cache)
  B   A with six threads
  Cs  `git diff --name-only <asking HEAD>` in each worktree, one after another
  C   the same, six processes in parallel
  C2  C plus `git ls-files --others` (untracked files), twelve processes
  D   statting three files per worktree (lockmaster's claimed paths — it names
      only the worktrees lockmaster manages, never a plain `git worktree add`)
"""
import os
import random
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

base = os.path.abspath(sys.argv[1])
os.makedirs(base, exist_ok=True)
os.chdir(base)
random.seed(1)
words = [f"w{i}" for i in range(2000)]
os.makedirs("repo", exist_ok=True)
for d in range(300):
    os.makedirs(f"repo/docs/d{d}", exist_ok=True)
for i in range(2500):
    with open(f"repo/docs/d{i % 300}/f{i}.md", "w") as fh:
        fh.write(f"# Doc {i}\n\n" + " ".join(random.choice(words) for _ in range(400)) + "\n")


def git(*args, cwd="repo"):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


git("init", "-q")
git("config", "user.email", "a@b.c")
git("config", "user.name", "t")
git("add", "-A")
git("commit", "-qm", "init")
for n in range(6):
    git("worktree", "add", "--detach", f"../wt{n}")
open("wt0/docs/d0/f0.md", "a").write("\nedited zero\n")
open("wt1/docs/d1/f1.md", "a").write("\nedited one\n")
open("wt1/docs/d1/new.md", "w").write("# New\n\nbrand new doc\n")
open("wt2/docs/d2/f2.md", "a").write("\ncommitted two\n")
git("commit", "-qam", "w2", cwd="wt2")

roots = [f"wt{n}" for n in range(6)]
head = subprocess.run(["git", "-C", "repo", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def walk_files(root):
    out = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith(".")]
        out += [os.path.join(dp, f) for f in fn if not f.startswith(".")]
    return out


files = {r: walk_files(r) for r in roots}


def stat_all(r):
    return sum(os.stat(p).st_size for p in files[r])


def scandir_stat(r):
    n, stack = 0, [r]
    while stack:
        with os.scandir(stack.pop()) as it:
            for e in it:
                if e.name.startswith("."):
                    continue
                if e.is_dir(follow_symlinks=False):
                    stack.append(e.path)
                else:
                    n += e.stat().st_mtime_ns
    return n


def timed(fn, n=7):
    fn()
    xs = []
    for _ in range(n):
        s = time.perf_counter()
        fn()
        xs.append((time.perf_counter() - s) * 1000)
    return round(statistics.median(xs), 1)


def a():
    for r in roots:
        stat_all(r)


def a2():
    for r in roots:
        scandir_stat(r)


def b():
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(stat_all, roots))


def cs():
    for r in roots:
        subprocess.run(["git", "-C", r, "diff", "--name-only", head], capture_output=True)


def c():
    for p in [subprocess.Popen(["git", "-C", r, "diff", "--name-only", head], stdout=subprocess.PIPE) for r in roots]:
        p.communicate()


def c2():
    procs = []
    for r in roots:
        procs.append(subprocess.Popen(["git", "-C", r, "diff", "--name-only", head], stdout=subprocess.PIPE))
        procs.append(subprocess.Popen(["git", "-C", r, "ls-files", "--others", "--exclude-standard"], stdout=subprocess.PIPE))
    for p in procs:
        p.communicate()


def d():
    for r in roots:
        for _ in range(3):
            os.stat(os.path.join(r, "docs/d0/f0.md"))


print(f"{sum(len(v) for v in files.values())} files over {len(roots)} worktrees; python {sys.version.split()[0]}; {os.uname().sysname} {os.uname().machine}")
print("A   stat every file, sequential, walk cached :", timed(a), "ms")
print("A2  scandir + stat every file, no walk cache :", timed(a2), "ms")
print("B   stat every file, 6 threads               :", timed(b), "ms")
print("Cs  git diff --name-only, sequential         :", timed(cs), "ms")
print("C   git diff --name-only, 6 parallel         :", timed(c), "ms")
print("C2  + untracked files, 12 parallel           :", timed(c2), "ms")
print("D   3 claimed files per worktree             :", timed(d), "ms")
