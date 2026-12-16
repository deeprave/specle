# Design: Short-term spec operation locks

## Overview

Implement a generic, process-held lock service in the Specle CLI. `specle lock` starts an internal `python -m specle.lock_holder` process on each supported operating system and waits for its acquisition result. The holder acquires the complete lock set and reports its PID; the public command prints that PID and exits. The holder retains the OS locks across the caller's ordinary tools, then exits on explicit unlock or hard expiry. The holder module has its own argparse interface and normal help, and is not a public Specle subcommand.

## Architecture

```text
skill → specle lock → internal lock-holder module → acquire sorted OS locks
      ← holder PID after acquisition ← result
skill → normal file edits while holder lives
skill → specle unlock PID → holder exits → OS releases locks
```

Use the existing `filelock` dependency with stable paths, preserved lock files and soft fallback disabled. The holder acquires the deduplicated names in deterministic lexical order; unwind all held locks on actual failure or acquisition timeout. The selected timeout bounds acquisition and also supplies the hard lifetime starting after complete acquisition. The caller releases and reacquires the expanded set when another spec becomes necessary and re-reads the records before mutation. If an operation requires an existing active spec but finds it missing or archived, it releases the locks and reports the changed state rather than recreating the spec. Definition may intentionally lock a name before its directory exists.

The original command waits for the holder's result; it must not print success until all locks are held. The internal holder must outlive the public command and close inherited output after the result. Use the same process contract across platforms without a fork-specific hand-off. `unlock` signals the holder PID and reports signalling success, not necessarily completed process exit. PIDs are accepted identifiers by explicit user decision.

## API and state

- `specle lock [--timeout Ns] <spec> [<spec>...]`: default hard lifetime 30 seconds; stdout contains only the holder PID on success. Contention waits until acquisition succeeds or the specified timeout elapses. Invalid arguments or actual process or locking failures return non-zero with an error on stderr.
- `specle unlock <pid>`: request holder termination and return zero when the signal succeeds, non-zero on error.
- Use `.specle/specs/<spec-name>.lock`; ensure `/specs/*.lock` is included in managed `.specle/.gitignore` during initialization and update without losing other ignore rules. The file is stable and has no Specle application data. Archival leaves individual lock files stable. `syncspecs` deletes obsolete individual lock files while holding exclusive collection locks and reports cleanup errors.
- Document the skill protocol, hard lifetime, re-read requirement, expanded-set reacquisition and no-user-wait rule. The initial change supplies a generic primitive rather than adding per-workflow mutation implementations or silently altering existing workflows.

## Error handling and limits

A lock held by another process is contention; wait until acquisition or the timeout rather than failing immediately. Missing or inaccessible workspaces, invalid names or lifetimes, unsupported OS lock primitives and actual process errors are reported without fabricating success. If acquisition or startup fails, release the entire acquired set. The PID is not a durable reservation or evidence of ownership after the holder exits. A hard expiry can occur while an external caller is writing; callers choose a pessimistic timeout appropriate to the operation, using 30 seconds by default or a larger value when warranted, finish before expiry, and unlock promptly when done. Do not add time-remaining checks or extension operations. OS locks do not interrupt or roll back external edits, and existing recovery remains necessary.

This design targets participating processes on a supported local filesystem. It does not promise cross-machine or network-filesystem coordination. Reservations, session-registry redesign and control-plane implementation remain independent work.

## Capability impact

Add a spec operation-locking capability describing acquisition, release, multi-spec ordering, hard expiry and the participating-caller protocol. Do not change current capability records until completion.

## Test strategy

Use real subprocesses and temporary Specle workspaces to exercise the supported CLI contract: internal holder acquisition and correct holder PID, ignored stable lock paths, waiting under contention, sorted multi-lock acquisition, explicit unlock, automatic hard expiry, expanded-set reacquisition and cleanup. Test observable outcomes without negative tests for removed interfaces. Use deterministic IPC and short controlled timeouts rather than sleeps as evidence where possible; cover platform-specific process behavior in supported CI. Run pytest, Ruff, formatting, ty and Specle validation.

## Collection lock protocol

Use stable, gitignored `.specle/specs/.lock`, `.specle/archive/.lock`, and `.specle/capability/.lock` collection locks. `--specs`, `--archive`, and `--capability` request exclusive collection locks; individual spec access holds the appropriate collection lock shared for the entire acquisition and holding of individual locks. An exclusive request subsumes a shared request for the same collection. Acquire collection locks in a single fixed global order, then individual spec locks lexically. The single acquisition timeout covers the complete set. Never upgrade in place: release every lock, reacquire the full required set in order, and reread state.

`syncspecs` requests all three collection locks for its inventory commit workflow and removes obsolete individual lock files while exclusivity is held. Archive workflows coordinate the active and archive collections, and distil coordinates the collections involved in capability mapping. Avoid holding locks across user decisions; reacquire and reread after confirmation. Keep the locking mechanism inside the CLI; skills choose resources and perform their existing edits. Select a cross-platform OS-backed shared/exclusive primitive and verify it through independent Windows and Unix processes; do not assume the existing exclusive-only filelock API supplies it.

## Skill-wide short-lock audit

Audit each installed skill and mirror applicable guidance into its distributed blueprint. Select individual spec names for bounded record work and collection locks for collection-wide scans or mutation and capability access. The current collection interface supplies exclusive locks for collection reads as well as writes. Take bounded snapshots and release before deliberation, user interaction, external calls, implementation, testing or delegation; reacquire and revalidate before each protected mutation. Never hold a lock across a call to another skill. Session registry locks and long-lived reservations are separate. Record the audit and verification in `skill-lock-audit.md`.

## Directory availability and selector coordination

Establish inventory directories on successful init and update. A holder checks for an existing `.specle` runtime, then creates only required missing collection directories before opening their stable lock files. Do not require specs for an archive- or capability-only lock. Creating a directory does not confer lock ownership.

All selector-mutating workflows acquire the exclusive specs collection lock before reading the selector for their check-and-update and any affected spec records. Acquire all required resources together in the global order; release before decisions or downstream skills, and reacquire and revalidate. This uses the existing collection lock rather than introducing another selector lock. Direct reconcile operations that rename records or retain an archive also take the exclusive specs collection lock around their selector updates.
