# Proposed capability changes

## Added: Spec operation locking

### Requirement: Coordinate short-term spec mutations

- **WHEN** a participant runs `specle lock [--timeout Ns] <spec> [<spec>...]`
- **THEN** Specle waits up to the specified acquisition timeout for all stable per-spec OS locks in lexical order and returns the holder PID only after acquisition; the holder releases them after the requested hard lifetime, defaulting to 30 seconds, or explicit unlock

- **WHEN** a participant runs `specle unlock <pid>`
- **THEN** Specle requests termination of the holder and reports success or failure; the holder's exit releases its OS locks

- **WHEN** an operation needs an additional spec after acquiring locks
- **THEN** it releases the full set, acquires the expanded set in lexical order, and re-reads the protected records before updating

Lock files are gitignored stable siblings of spec directories. Their presence does not indicate that a lock is held. Callers must finish protected edits within the hard lifetime and preserve interrupted-operation recovery. Durable reservations are separate work.

- **WHEN** an individual spec is locked
- **THEN** the CLI holds its collection lock shared while acquiring and holding the individual lock

- **WHEN** a participant requests `--specs`, `--archive`, or `--capability`
- **THEN** the CLI acquires the named collection exclusively, with all collection locks ordered before individual locks

- **WHEN** syncspecs commits inventory changes
- **THEN** it holds the relevant collections exclusively and removes obsolete individual lock files while protected

- **WHEN** an operation needs a new lock or lock mode
- **THEN** it releases the whole set, reacquires it in order, and rereads protected state

- **WHEN** a skill performs a bounded spec, archive or capability operation
- **THEN** it acquires the relevant short locks, rereads state before mutation and releases them before user interaction, external operations, long-running work or another skill

- **WHEN** Specle is initialised or updated
- **THEN** its inventory collection directories exist; lock acquisition also handles missing requested collections in an existing runtime

- **WHEN** a workflow checks and updates the current-change selector
- **THEN** it holds the exclusive specs collection lock and rereads the selector and affected records before mutation
