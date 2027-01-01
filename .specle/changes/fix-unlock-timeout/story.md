# Fix unlock timeout and lock timing trace

## Defect

`specle unlock <pid>` currently sends `SIGTERM` and reports success as soon as the signal is sent, without confirming the holder has exited. If signalling fails, it reports the failure immediately even though the holder may release its locks on reaching its hard lifetime. The caller cannot reliably tell when it is safe to continue.

In this environment, acquiring a lock in one shell tool invocation and attempting to unlock it in another returns `Operation not permitted`. The same lock can be released when acquisition and unlock occur in one shell invocation. An ordinary detached process exhibited the same cross-invocation signal failure. A second acquisition waited until the original holder expired and then succeeded. This is evidence of an environment-dependent signalling restriction, not evidence that normal contention is broken.

## Expected behaviour

Unlock requests termination and waits for the specific holder to exit, with a reasonable bounded deadline. A successful signal alone is not a completed unlock. If signalling fails, unlock still waits for the holder to exit naturally; it reports a clear, prominent failure and non-zero status only when the wait expires without confirming exit. A holder that has exited by the deadline is not reported as a failure merely because signalling failed. Use the PID returned by lock to identify the holder. PID reuse is an acknowledged theoretical edge case, not a reason to introduce a separate process-identity mechanism for this fix. Preserve a safe, bounded diagnostic when holder identity, exit or expiry cannot be established.

Determine the wait from the holder's configured hard expiry plus an appropriate grace period, including non-default lifetimes. The current default hold is 30 seconds; 10 seconds of grace is a starting proposal, not a measured filesystem guarantee. Make the timeout bounded even when metadata is unavailable. The exact mechanism and fallback are implementation choices to establish through evidence. This fix does not make the hard lifetime safe for operations that outlast it; preserve existing acquisition, lifetime and contention semantics and report that separate risk.

## Lock timing trace

Emit lock timing events at trace level under normal logging configuration. Trace events cover acquisition requested, acquired, acquisition timeout, release and expiry where observable, and include a concise description of the operation or resource, lock type, correlation identity, configured acquisition and hold timeouts, elapsed acquisition time, time held when known, and outcome. Measure durations with a monotonic clock. A description is sufficient; an exhaustive list of locked names is not required. Preserve honest unknown outcomes when a holder exits unexpectedly. Do not require a separate logger or sink. Do not emit trace events at normal logging levels, corrupt the successful lock command's PID-only standard output, or introduce persistent logs by default.

The CLI currently has no logging framework or log-level configuration, and the holder redirects standard output and error after acquisition. Provide a usable normal trace-level configuration and make holder events observable without assuming existing logging infrastructure. Reconcile project logging guidance with the agreed behaviour. Avoid unnecessary disclosure of paths or other sensitive data.

## Regression evidence

Exercise successful termination followed by confirmed exit, delayed natural exit after a signalling failure, timeout and a clear non-zero error for a holder that remains, non-default holder lifetimes, and process visibility limitations. Verify a waiting contender remains blocked until release or expiry. Exercise trace enablement and disabled defaults, acquisition and hold durations and outcomes across holder processes, including normal PID-only output. Test the supported Unix and Windows behaviour where available; report platform or mounted-filesystem gaps honestly.
