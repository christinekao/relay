# Relay

**[Download Relay v0.1.0 (ZIP)](https://github.com/christinekao/relay/releases/download/v0.1.0/relay-0.1.0.zip)** · [SHA-256](https://github.com/christinekao/relay/releases/download/v0.1.0/relay-0.1.0.zip.sha256) · [繁體中文](README.zh-TW.md) · [Architecture](docs/product/architecture/CURRENT_ARCHITECTURE.md) · [Usage rights](LICENSE)

**Hand off a coding task without handing off a stale test result.**

One session fixes free shipping at $50. The check passes. Someone changes `>=` back to
`>` without committing. The next agent sees the same commit and a reassuring summary.
Relay catches the changed file before the agent trusts that summary.

![Demo of a passing check that becomes stale after an uncommitted edit to shipping.py](docs/product/relay-demo.gif)

Relay saves the goal, a previous attempt, the next step and one check in a local Git
worktree. A new session can compare that evidence with HEAD and the selected files.
The CLI needs Git and Python 3.7+ on macOS or Linux. No pip install or API key is needed for the CLI.

**Free for noncommercial use.** Download and run Relay for personal learning,
hobby projects and noncommercial research. Use in a for-profit business, paid
client work, commercial product development and resale are prohibited.
Share the official link. See the [Relay Noncommercial License](LICENSE) for terms.

## Try the demo

From the unpacked Relay folder, run

```sh
python3 scripts/demo
```

The disposable repo prints **PASS**, then **STALE** and `Changed since save: shipping.py`.
Your project is untouched.

<details>
<summary>Static handoff diagram</summary>

![Relay flags a stale shipping check during handoff](docs/product/architecture/diagrams/relay.svg)

</details>

## Install the project skill

Run this from the Relay folder. Replace the example path with the root of a trusted
Git worktree that has at least one commit.

```sh
python3 scripts/install "/path/to/your/project"
```

Open a fresh session in that project. Use the same worktree for both sessions.
Pick the command for your client. These are chat prompts, not shell commands.

| Client | Before switching | When returning |
|---|---|---|
| Claude Code | `/relay save` | `/relay resume` |
| Codex CLI or IDE | `$relay save` | `$relay resume` |

Save at the end of a task so the agent has context. You can specify the files and
the check explicitly, e.g. `$relay save Include shipping.py and check.py. Run python3 check.py.`
The [skill](skills/relay/SKILL.md) asks the agent to summarize the task and run only an
authorized, repeatable check. Without one, expect **UNVERIFIED**. Inspect any proposed
command before approving it. Resume reports the evidence and a next step.

**Verified in both directions.** In one synthetic Git worktree on macOS,
Claude Code 2.1.358 saved a passing check. After an uncommitted edit,
Codex CLI 0.180.0 returned the same task ID and flagged `shipping.py` as **STALE**.
Codex then saved a different task and Claude returned its new ID and **PASS**.
Neither resume changed the note or ran the check again.

**If the client stops before Relay runs**

- Claude Code rejected the inherited model in our trial. Starting the same subscription
  session with `claude --model sonnet` worked. Choose a model your account supports.
  This flag applies to that session only.
- Saving requires permission to write the current worktree's Git metadata. Our
  non-interactive Codex save used a workspace sandbox with that directory explicitly
  writable in a disposable test repository. In a real project, review the proposed
  save and approve only the necessary operation. If permission is unavailable,
  use the direct CLI instructions below. Resume needs only read access.

**What changes on disk?** The installer adds `SKILL.md` and `scripts/relay.py` under both
`.agents/skills/relay/` and `.claude/skills/relay/` in the target. These ordinary files may
appear in Git status. Keep them local unless authorized to redistribute them.
There is no global installation. Identical installs are safe to repeat.
Conflicting files or symlinked installation paths stop the installer.

**Remove or upgrade.** Use the original distribution to remove its matching files before
installing a different version. Back up and resolve local edits first. This leaves the
handoff and unrelated files intact.

```sh
python3 scripts/install "/path/to/your/project" --uninstall
```

## Use the CLI directly

If your client does not discover the skill, cannot write Git metadata, or requires
sign-in, use the same handoff from a terminal. If there is no note, check the worktree and
save first. A clone, another worktree or a cloud session cannot see your local note.

**1. Pick the handoff point.** Keep [relay.py](src/relay.py) anywhere on your machine.
In a terminal at the root of the toolkit, remember its path.

```sh
relay="$PWD/src/relay.py"
```

**2. Save in the target repository.** In that same shell, change to the root of your
own Git worktree with at least one commit. Adapt this shipping example to your files
and a check you trust. List the test file too. Put `--run` last.

```sh
python3 "$relay" save shipping.py check.py \
  --goal 'Free shipping from $50' \
  --tried 'A strict > excluded $50. Switched to >=.' \
  --next 'Add the $49 case.' \
  --run python3 check.py
```

**3. Resume.** From the same worktree root, read the result. If you opened another
shell, replace `"$relay"` with the full path to `src/relay.py`.

```sh
python3 "$relay" resume
```

## Read the first line

| Result | Exit | What the next session knows |
|---|---:|---|
| PASS | 0 | The recorded command exited 0. The selected bytes and HEAD match. |
| FAIL | 1 | The command exited nonzero. The note includes its exit code. |
| STALE | 2 | HEAD or a selected file changed, disappeared or became unreadable. Inspect it first. |
| UNVERIFIED | 3 | No command ran. Choose a check before claiming success. |
| Error | 4 | Relay couldn't save or read the handoff. A previous note may remain. |

## Where trust stops

- **One local slot per worktree.** Each successful save replaces the previous note under
  `git rev-parse --git-path relay.json`. A failing check is still a saved result.
  Use one writer at a time. The record stays outside tracked files and won't follow a clone.
- **You choose the scope.** Use regular files relative to the root. Include important
  dependencies. Relay compares bytes and HEAD at observation time. It misses unlisted
  files, permission changes, environment drift and changes reverted between observations.
  PASS says nothing about untested cases like $49.
- **Keep secrets out.** The local JSON is plain text. It holds notes, paths, digests,
  commit ID, command arguments and status. Test output goes to the terminal.
  Relay itself makes no network requests. Your command can. Use a trusted checkout.
  A local writer can edit the record. Review it before sharing.
- **The CLI runs locally.** A connected agent may send what it reads to its provider.
  Relay never imports chat history. The resume command never runs the stored check.

## Why start with a handoff?

A conversation summary can preserve *why* you tried something. Git can show *what*
changed. Relay connects both to the particular check you ran, including edits you
never committed. That's the first piece of this harness. The rest of the workflow
stays yours.

## Where Relay fits

This repository ships Relay. The diagram also shows existing workflows, a separate prototype and planned tools.

![Agent Harness concept with routing, execution, handoff and feedback. Only Relay ships in this repository.](docs/product/architecture/diagrams/agent-harness.svg)

[Read the implementation](src/relay.py) · [Inspect the tests](tests/test_relay.py) · [Run the demo](scripts/demo)
