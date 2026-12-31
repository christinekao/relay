# Relay maps

## Workspace Boundary Map
```text
operator → target Git root → selected regular files (read)
                          ↳ worktree Git metadata (read/write relay.json)
```
Git defines the root. Outside paths are rejected. Check with an external file.

## Repository Responsibility Map
```text
scripts/install → target worktree → Codex + Claude Code skill directories
                                  ↳ each uses a copy of src/relay.py
                → tests/test_relay.py → disposable Git repository
```
The script runs from the target root without installation. The demo uses a separate temporary directory.

## Authority and Ownership Map
```text
human → task notes and allowed command
Git + filesystem → current commit and selected bytes
child process → observed exit code
```
Notes cannot grant permissions. A missing command yields UNVERIFIED. A passing exit code cannot establish intent.

## Runtime and Data Flow Map

![Relay records a passing check, detects an uncommitted edit to shipping.py and marks the result STALE on resume.](relay.svg)

`save` snapshots HEAD and the selected files, optionally runs a check, compares the inputs again and replaces the local record.
`resume` compares that record with the current worktree and prints Markdown.
Only save launches the supplied command. Check a counter before and after resume.
Changes during a run invalidate the result even if the old bytes return later.

## Change Delivery Flow
```text
maintainer → scripts/check --full → local Git → reviewed release archive
```
The maintainer owns delivery. CI checks pushes and pull requests on Linux and macOS when enabled. No automated publishing step.

## Open questions
Automatic selection of all dependencies and test adequacy have **Insufficient evidence**.
Both remain outside the tool's guarantees.
