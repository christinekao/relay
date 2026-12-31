#!/usr/bin/env python3
"""Relay — leave a coding task with a check the next session can inspect."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(4, "relay: " + message + "\n")


def git(*args):
    return subprocess.check_output(
        ["git", *args], stderr=subprocess.DEVNULL, text=True
    ).rstrip("\n")


def fingerprint(name):
    path = Path(name)
    if (path.is_absolute() or ".." in path.parts or ".git" in path.parts
            or path.resolve() != Path.cwd() / path or not path.is_file()):
        raise ValueError("Choose regular, non-symlink files inside the repo.")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def changes(note):
    changed = []
    if git("rev-parse", "--verify", "HEAD") != note["head"]:
        changed.append("HEAD")
    for name, previous in note["files"].items():
        try:
            if fingerprint(name) == previous:
                continue
        except (OSError, ValueError):
            pass
        changed.append(name)
    return changed


def save(args, target):
    if args.run == [] or not all(s.strip() for s in (args.goal, args.tried, args.next)):
        raise ValueError("Provide nonempty notes and a command if using --run.")
    record = dict(goal=args.goal, tried=args.tried, next=args.next,
                  head=git("rev-parse", "--verify", "HEAD"),
                  files={path: fingerprint(path) for path in args.files},
                  command=args.run, code=None, unstable=[])
    if args.run:
        # Only execute explicit arguments from this invocation, never saved text.
        record["code"] = subprocess.run(args.run, stdout=sys.stderr).returncode
        record["unstable"] = changes(record)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        try:
            tmp.write(json.dumps(record).encode())
            tmp.close()
            os.replace(tmp.name, target)
        finally:
            if os.path.exists(tmp.name):
                os.unlink(tmp.name)
    return record


def report(note):
    # A consumer may use just the first line. Validate before printing any verdict.
    if (not isinstance(note, dict)
            or not all(isinstance(note.get(k), str) and note[k].strip()
                       for k in ("goal", "tried", "next", "head"))
            or not isinstance(note.get("unstable"), list)
            or not all(isinstance(name, str) for name in note["unstable"])):
        raise ValueError("Invalid handoff. Save a new one.")
    if (not isinstance(note.get("files"), dict) or not note["files"]
            or not all(isinstance(digest, str) for digest in note["files"].values())):
        raise ValueError("Invalid file list.")
    command, code = note["command"], note["code"]
    if command is None and code is None:
        check = "No check recorded"
    elif (isinstance(command, list) and command and type(code) is int
          and all(isinstance(arg, str) for arg in command)):
        check = " ".join(map(shlex.quote, command)) + " (exit %s)" % code
    else:
        raise ValueError("Invalid check.")
    changed = changes(note)
    if changed or note["unstable"]:
        status, result = "STALE", 2
    elif code is None:
        status, result = "UNVERIFIED", 3
    elif code:
        status, result = "FAIL", 1
    else:
        status, result = "PASS", 0
    print("# Relay · " + status)
    if note["unstable"]:
        print("Changed during check: " + ", ".join(note["unstable"]))
    if changed:
        print("Changed since save: " + ", ".join(changed))
    if result == 2:
        print("Review changes and run a fresh check before relying on this result.")
    print("\n- Goal: " + note["goal"])
    print("- Tried: " + note["tried"])
    print("- Recorded check: " + check)
    print("- Scope: " + note["head"][:10] + " · " + ", ".join(note["files"]))
    print("- Suggested next step: " + note["next"])
    return result


def main():
    parser = Parser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="action")
    capture = commands.add_parser("save", help="Replace this worktree's handoff")
    capture.add_argument("files", nargs="+", help="Relative paths from repository root")
    for field in ("goal", "tried", "next"):
        capture.add_argument("--" + field, required=True)
    capture.add_argument("--run", nargs=argparse.REMAINDER, help="Last option, then argv")
    commands.add_parser("resume", help="Read the handoff without rerunning its command")
    args = parser.parse_args()
    if Path(git("rev-parse", "--show-toplevel")) != Path.cwd():
        raise ValueError("Start in the Git repository root.")
    target = Path(git("rev-parse", "--git-path", "relay.json"))
    if args.action == "save":
        note = save(args, target)
    else:
        if target.is_symlink() or not target.is_file():
            raise ValueError("No local handoff. Run save first.")
        note = json.loads(target.read_bytes())
    return report(note)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError:
        print("relay: Use a Git root with a commit.", file=sys.stderr)
        sys.exit(4)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        print("relay:", error, file=sys.stderr)
        sys.exit(4)
