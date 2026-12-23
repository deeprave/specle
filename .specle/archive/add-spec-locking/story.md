# Add short-term spec operation locks

## Problem

Specle skills and processes can update the same spec records concurrently. Coordinated changes across multiple specs, such as dependencies or sidecar links, need short-term mutual exclusion without requiring every combination of edits to be implemented as a dedicated CLI operation.

## Intended outcome

Provide an operating-system-backed operation lock for each spec, usable by agents and processes on supported operating systems. Its stable, gitignored lock file is `.specle/specs/<spec-name>.lock`, a sibling of the spec directory. It contains no application data, and its existence does not mean it is held. Do not delete it on normal release or archival; `syncspecs` cleans obsolete individual files under exclusive collection locks.

`specle lock [--timeout Ns] <spec> [<spec>...]` starts an internal `python -m specle.lock_holder` process, waits for that process to acquire the requested locks, and prints its PID on stdout only after successful acquisition. The same process arrangement is used on supported operating systems; the internal module uses normal argument parsing and is not a public subcommand. Acquisition waits for contention until the specified timeout, then exits non-zero on timeout or other failure. After successful acquisition, the holder retains the locks for the specified hard lifetime, defaulting to 30 seconds, or until `specle unlock <pid>` signals it. Unlock returns zero on successful signalling and non-zero on error; process exit releases its OS locks.

For multiple specs, acquire locks in lexical order by spec name. After all locks are held, re-read the protected records before mutation. If an operation requiring an existing active spec discovers it is gone or archived, release the locks and report the changed state; do not recreate it. Definition operations may intentionally lock a name before its spec exists. If another lock is needed, release the complete set, acquire the expanded set in lexical order, and re-read before updating. Release all held locks after the operation or on acquisition failure. Never hold the locks while awaiting a user decision.

## Boundaries

- This change provides the generic operation-lock mechanism and the documented protocol for skills. It must support arbitrary agent file edits while the holder lives; it does not require dedicated CLI implementations for each mutation combination.
- A holder's lifetime is a hard limit, not durable ownership. Callers choose a pessimistic timeout suitable for the operation, finish within it, and unlock promptly when done; do not add time-remaining checks or extension operations. Locks do not make multiple writes atomic or replace existing interrupted-operation recovery.
- Stable lock files are ignored by Git and remain in place after ordinary release. Archival leaves individual lock files in place. `syncspecs` removes obsolete ones only while holding exclusive collection locks, reporting cleanup errors. An operating-system-backed lock, not file existence, represents exclusion.
- Durable reservations are separate work in `add-spec-reservation`. Session-registry restructuring and future shared-control-plane coordination are separate changes, with no inferred dependency.
- Supported agents and operating systems must be able to use the same CLI contract; no cross-machine or network-filesystem guarantee is assumed.

## Verification direction

Exercise first acquisition and creation, contention and subsequent acquisition, deterministic multi-spec acquisition, release and reacquisition with an expanded set, explicit unlock, hard expiry, and failure cleanup. Verify portable process and lock behavior on supported operating systems and ensure existing unrelated work remains unchanged. Do not add negative regression tests that merely assert removed interfaces are absent.

## Collection locking

Add `--specs`, `--archive` and `--capability` to `specle lock` for exclusive access to the corresponding inventory collections. Individual spec locks also hold a shared collection lock while waiting and during the protected operation. The CLI acquires collection locks in a fixed global order, then individual spec locks lexically; if a caller needs more locks or a different mode it releases the full set, reacquires, and rereads. `syncspecs` locks all three collections around its commit workflow and cleans obsolete individual lock files; archive and distil request the collections they operate on. Release locks before user decisions. Verify the shared/exclusive mechanism on Windows and Unix.

## Skill-wide short locks

Audit every installed skill and supply matching installed and distributed guidance for bounded active-spec, archive and capability access. Use individual spec locks for named records and collection locks for bulk scans or changes; capability reads and writes coordinate through the capability collection. Release before user decisions, external operations, implementation, testing and invoking another skill; reacquire and reread before protected mutation. Long-term reservations and the session registry are separate.

## Collection availability and selection

Initialisation and update establish the specs, archive and capability directories. Lock acquisition also creates any missing requested collection directories within an existing Specle runtime, including collection-only requests without a specs directory. Workflows use the exclusive specs collection lock for bounded `.specle/current-change` check-and-update operations, rereading state after acquisition and releasing before decisions. Strengthen the existing expiry and collection-order tests to demonstrate actual blocking.
