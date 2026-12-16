# Requirements: Short-term spec operation locks

## Requirement 1: Acquire stable per-spec locks

1. Each spec operation lock SHALL use the stable, gitignored sibling path `.specle/specs/<spec-name>.lock` and contain no Specle application data.
2. `specle lock [--timeout Ns] <spec> [<spec>...]` SHALL wait for exclusive operating-system-backed locks, print the holder's PID only after all requested locks are acquired, and exit zero on success or non-zero on failure.
3. Contention SHALL wait up to the specified acquisition timeout rather than fail immediately because another operation holds a lock. Creating or opening the same stable file concurrently SHALL not grant ownership until the OS lock is acquired.
4. The holder SHALL retain acquired locks for the specified hard lifetime after acquisition, defaulting to 30 seconds, or until explicitly unlocked. The same specified duration also bounds acquisition. The caller SHALL complete protected updates within that lifetime.
5. `specle unlock <pid>` SHALL request holder termination, returning zero on successful signalling and non-zero on error; holder exit releases its OS locks. Normal release SHALL NOT delete the stable lock files. Archival SHALL leave individual lock files in place; `syncspecs` SHALL remove obsolete spec lock files while it holds exclusive collection locks, reporting cleanup errors.

## Requirement 2: Coordinate multiple specs

1. The holder SHALL acquire all requested spec locks in lexical name order and release already-acquired locks if acquisition fails.
2. A skill or process SHALL re-read protected records after all requested locks are held and before mutation. If an operation requiring an existing active spec finds it missing or archived, it SHALL release its locks and report the changed state without recreating the spec; a definition operation may intentionally lock an unused name.
3. If an additional spec becomes necessary, the caller SHALL release all held locks, acquire the expanded set in lexical order, and re-read the records before updating.
4. Locks SHALL NOT be held while waiting for a user decision. Locks do not make multi-file updates atomic or replace recovery procedures.

## Requirement 3: Portable generic operation

1. The CLI contract SHALL support skills performing arbitrary coordinated edits across their normal tool calls while the holder lives, without implementing each edit combination as a Specle command.
2. The implementation SHALL work on supported operating systems and report actual acquisition or signalling errors without treating normal lock contention as an error.
3. Durable reservations, session-registry redesign and future control-plane coordination SHALL remain separate work and SHALL NOT be inferred as prerequisites.
4. Verification SHALL exercise supported single- and multi-spec acquisition, contention, explicit unlock, hard expiry, expanded-set reacquisition and cleanup, with applicable project quality gates.

## Requirement 4: Coordinate collections

1. `specle lock` SHALL accept `--specs`, `--archive`, and `--capability` to request exclusive locks for `.specle/specs/.lock`, `.specle/archive/.lock`, and `.specle/capability/.lock`, respectively; options SHALL be usable without individual spec names and in combination with them.
2. An individual spec operation SHALL retain a shared lock on its containing collection throughout acquisition and holding of its individual lock, so exclusive collection operations wait for holders and waiters to finish. The CLI SHALL manage this protocol.
3. The holder SHALL acquire every required collection lock in a fixed global order before acquiring individual spec locks in lexical name order. A caller needing an additional lock or a different lock mode SHALL release the entire set, reacquire the complete set in order, and reread protected records; it SHALL NOT upgrade a held lock in place. One acquisition timeout SHALL bound the whole set.
4. `syncspecs` SHALL request exclusive locks for specs, archive and capability during its inventory commit workflow and remove obsolete individual lock files while those collection locks are held. Archive and capability-mapping workflows including distil SHALL request the collections they need. Release locks before awaiting user input and reacquire and reread afterward.
5. Collection locks SHALL use portable operating-system-backed shared and exclusive locking on supported Windows and Unix systems, with independently verified process contention and failure handling. Stable collection lock files SHALL be gitignored and SHALL NOT be deleted during ordinary operation.

## Requirement 5: Apply short locks across skills

1. Audit every installed skill for bounded access to active specs, archives and capabilities, distinguish short operations from longer-term reservations, and record each applicable lock set and excluded skill.
2. Applicable installed skills and distributed blueprints SHALL acquire the appropriate spec and collection locks for bounded coherent reads and mutations, reread state after acquisition and release before user input, external operations, long-running work or handing off to another skill.
3. Collection-wide mutations and scans SHALL use appropriate collection locks; capability readers and writers SHALL coordinate through the capability collection. Registry and session coordination remain separate.

## Requirement 6: Initialise collections and coordinate selection

1. Successful `specle init` and `specle update` SHALL establish the specs, archive and capability directories. Lock acquisition SHALL create missing requested collection directories within an existing Specle runtime, without requiring an unrelated specs directory for a collection-only request.
2. Workflows that check and mutate `.specle/current-change` SHALL use the exclusive specs collection lock for the bounded check-and-update, rereading the selector and affected records after acquisition. They SHALL release before user decisions and reacquire and revalidate before writing.
3. Existing expiry and collection-order process tests SHALL establish that waiters remain blocked while the applicable locks are held and proceed after release or expiry.
