"""The `landing` command — SR-ARCHITECTURE decision 14.

Python >= 3.9, standard library only (decision 2). Exit codes: 0 done, 1 a
change went red or a check found a problem, 2 refused or misused.
"""
import argparse
import os
import sys

from landing import __version__

# command -> what it does (decision 14's table)
COMMANDS = {
    "start": "branch + worktree + claim for a work item",
    "claim": "widen the claim: claim add <path>…",
    "submit": "commit the claimed paths, join the queue, start landing",
    "run": "land queued changes, one at a time",
    "queue": "what is waiting, landed or red",
    "status": "live sessions, changes, worktrees, disk use; --now prints work/NOW.md",
    "abandon": "drop a change; remove its worktree only if nothing is lost",
    "save": "land edits made in main's checkout; hand them to Claude Code where this surface cannot commit",
    "pickup": "land the edits other surfaces handed over",
    "sync": "land this session's open changes now (the kit's hooks, at the end of a turn)",
    "can-commit": "say whether this surface can commit (exit 0) or must hand off (exit 1)",
    "doctor": "stale locks, orphan worktrees, unmerged branches, kit mismatch",
    "regen": "rebuild the generated files landing.toml lists",
    "drivers": "register the structural merge drivers; write .gitattributes from [merge]",
    "merge-driver": "what git runs for a structural merge (installed by `drivers`)",
}


def _parser():
    p = argparse.ArgumentParser(prog="scripts/land",
                                description="Lands AI-agent changes into main one at a time, without ever losing work.")
    p.add_argument("--version", action="version", version="scripts/land " + __version__)
    sub = p.add_subparsers(dest="command", metavar="<command>")

    s = sub.add_parser("start", help=COMMANDS["start"])
    s.add_argument("item")
    s.add_argument("--paths", nargs="+", required=True, metavar="PATH")

    s = sub.add_parser("claim", help=COMMANDS["claim"])
    s.add_argument("action", choices=["add"])
    s.add_argument("paths", nargs="+")
    s.add_argument("--item")

    s = sub.add_parser("submit", help=COMMANDS["submit"])
    s.add_argument("-m", "--message", default="")
    s.add_argument("--item")
    s.add_argument("--no-run", action="store_true", help="queue only; do not start landing")

    sub.add_parser("run", help=COMMANDS["run"])
    sub.add_parser("queue", help=COMMANDS["queue"])

    s = sub.add_parser("status", help=COMMANDS["status"])
    s.add_argument("--now", action="store_true", help="print work/NOW.md as it should be")
    s.add_argument("--write-now", action="store_true", help="write work/NOW.md")

    s = sub.add_parser("abandon", help=COMMANDS["abandon"])
    s.add_argument("--item")

    s = sub.add_parser("save", help=COMMANDS["save"])
    s.add_argument("paths", nargs="+", metavar="PATH")
    s.add_argument("-m", "--message", required=True)
    s.add_argument("--item", help="the work item, when there is one (default: save-<time>)")
    s.add_argument("--by", default="", help="who hands it over, for the record (e.g. \"Cowork\")")
    s.add_argument("--handoff", action="store_true", help="hand off even where this surface could commit")

    sub.add_parser("pickup", help=COMMANDS["pickup"])

    s = sub.add_parser("sync", help=COMMANDS["sync"])
    s.add_argument("--session", default="")
    s.add_argument("--cwd", default="")
    s.add_argument("--final", action="store_true", help="the session is ending: land and clean up")
    s.add_argument("--no-adopt", action="store_true", help="do not adopt a worktree landing did not create")
    s.add_argument("--pickup", action="store_true", help="then land the handoffs too")

    sub.add_parser("can-commit", help=COMMANDS["can-commit"])

    sub.add_parser("doctor", help=COMMANDS["doctor"])

    sub.add_parser("regen", help=COMMANDS["regen"])
    sub.add_parser("drivers", help=COMMANDS["drivers"])

    s = sub.add_parser("merge-driver", help=COMMANDS["merge-driver"])
    s.add_argument("args", nargs=argparse.REMAINDER)
    return p


def main(argv=None):
    from landing.config import ConfigError
    from landing.repo import LandingError

    args = _parser().parse_args(argv)
    if not args.command:
        _parser().print_help()
        return 0
    try:
        return _dispatch(args)
    except (LandingError, ConfigError) as e:
        print("scripts/land {}: {}".format(args.command, e), file=sys.stderr)
        return 2


def _out(text):
    print(text)


def _save(repo, args):
    from landing import land, surface
    paths = land._relative(repo, args.paths)
    ok, why = (False, "asked to hand off") if args.handoff else surface.can_commit(repo)
    if ok:
        change = land.save(repo, paths, args.message, item=args.item, out=_out)
        if change is None:
            print("nothing uncommitted under " + ", ".join(paths))
            return 0
        return 1 if change["status"] == "red" else 0
    h = land.handoff(repo, paths, args.message, item=args.item, by=args.by)
    if h is None:
        print("nothing uncommitted under " + ", ".join(paths))
        return 0
    print("handed off {}: {} file{} ({}).".format(h["item"], len(h["files"]), "s" * (len(h["files"]) != 1), why))
    print("The next Claude Code session in this repository lands it — nothing else to do here.")
    return 0


def _dispatch(args):
    from landing import land
    from landing.repo import Repo

    if args.command == "merge-driver":
        from landing import merge
        return merge.main(args.args)

    repo = Repo(os.getcwd())
    if args.command == "start":
        change, overlaps = land.start(repo, args.item, args.paths, os.environ.get("CLAUDE_SESSION_ID", ""))
        print("started {} on {}: work in {}".format(change["item"], change["branch"], change["worktree"]))
        print("claim: " + ", ".join(change["paths"]))
        for other, path in overlaps:
            print("note: {} also claims {} — whichever lands second may go red".format(other, path))
        return 0
    if args.command == "claim":
        change = land.claim_add(repo, repo.current_change(args.item), args.paths)
        print("claim of {}: {}".format(change["item"], ", ".join(change["paths"])))
        return 0
    if args.command == "submit":
        change = land.submit(repo, repo.current_change(args.item), args.message, out=_out)
        print("queued " + change["item"])
        if args.no_run:
            return 0
        land.run(repo, out=_out)
        return 1 if repo.load(change["item"])["status"] == "red" else 0
    if args.command == "run":
        land.run(repo, out=_out)
        return 0
    if args.command == "queue":
        print("\n".join(land.queue_lines(repo)))
        return 0
    if args.command == "abandon":
        land.abandon(repo, repo.current_change(args.item), out=_out)
        return 0
    if args.command == "save":
        return _save(repo, args)
    if args.command == "pickup":
        results = land.pickup(repo, out=_out)
        if not results:
            print("no handoffs")
        return 1 if any(r in ("red", "failed") for _, r, _ in results) else 0
    if args.command == "sync":
        queued = land.sync(repo, session=args.session or os.environ.get("CLAUDE_SESSION_ID", ""),
                           cwd=args.cwd or None, final=args.final, adopt_cwd=not args.no_adopt, out=_out)
        if not queued:
            print("nothing to land")
        if args.pickup:
            land.pickup(repo, out=_out)
        return 0
    if args.command == "can-commit":
        from landing import surface
        ok, why = surface.can_commit(repo)
        print("yes — this surface lands its own changes" if ok else "no — {}; `scripts/land save` hands "
              "edits to the next Claude Code session".format(why))
        return 0 if ok else 1
    if args.command == "status":
        from landing import now, status
        if args.write_now:
            print("work/NOW.md " + ("written" if now.write_if_present(repo) else "not kept here"))
            return 0
        if args.now:
            sys.stdout.write(status.now_text(repo))
            return 0
        print("\n".join(status.report(repo)))
        return 0
    if args.command == "doctor":
        from landing import doctor
        problems = doctor.check(repo)
        print("\n".join(problems) if problems else "all well")
        return 1 if problems else 0
    if args.command == "regen":
        from landing import generated
        done = generated.regen(repo.toplevel, repo.config)
        print("rebuilt: " + (", ".join(done) if done else "nothing — landing.toml lists no [generated] paths"))
        return 0
    if args.command == "drivers":
        from landing import drivers
        changed = drivers.install(repo)
        print("merge drivers registered in .git/config"
              + ("; .gitattributes written — commit it" if changed else ""))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
