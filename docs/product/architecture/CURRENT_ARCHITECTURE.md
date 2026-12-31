# Relay architecture

[Five maps and their checks](diagrams/relay.md) · [Try the handoff](../../../README.md)

![Relay records a passing check, detects an uncommitted edit to shipping.py and marks the result STALE on resume.](diagrams/relay.svg)

## How the clients connect

The [installer](../../../scripts/install) copies the same [skill](../../../skills/relay/SKILL.md)
and [CLI](../../../src/relay.py) into the target project's Codex and Claude Code skill
directories. No shared service or global configuration is required. The operator
chooses the worktree. The client supplies task context and invokes the local script.
Both clients use the same per-worktree record.

A save can run the explicitly supplied command with the caller's permissions.
Resume only reads the record and scoped inputs. A note cannot authorize a new action.
The CLI performs no network I/O. AI clients and supplied commands may use the network.

## Scope

Relay links one task, one command result and one snapshot. Each worktree has a single
replaceable record at `git rev-parse --git-path relay.json`. The record contains the
goal, previous attempt, next step, command arguments, exit status, commit ID, selected
paths and SHA-256 content digests. A flag marks changes detected during the check.
There is no background service. Local writers are trusted. Use one writer at a time.

The check is an observation. Whether its assertions cover the user's goal remains
a human decision. For unselected inputs and external services there is **Insufficient evidence**.

## Wider design

The other layers describe existing practices, a separate prototype and future ideas. Relay runs independently.

![Agent Harness concept with routing, execution, handoff and feedback. Only Relay ships in this repository.](diagrams/agent-harness.svg)
