# Performance

logme is designed to keep the common path small, but the performance story is
best understood as a set of concrete mechanisms rather than a blanket claim.

## What keeps overhead low

### Compile-time removal

When `_LOGME_ACTIVE` is false, the macros compile to an inert branch.
That is the strongest “zero-cost” mode in the project: no logging work is done
at runtime because the call site is effectively removed.

### Early runtime precheck

For calls that provide an explicit `ChannelPtr`, and for `Do` macros that can
resolve the channel before preparation code runs, `Detail/Precheck.h` can reject
the call before expensive user expressions are evaluated.

This is narrower than “all disabled logs are free”, but it is still a valuable
optimization for carefully written hot paths.

### Call-site caching

Macros use a static `ContextCache` per call site. This reduces repeated setup
work for method/file/line metadata.

### Batching in `FileBackend`

`FileBackend` does not synchronously write every line.
It batches through `BufferQueue` and a shared file-manager thread, reducing I/O
pressure in high-throughput scenarios.

## What adds overhead

The following features are intentionally optional because they cost something:

- `std::format` formatting
- per-message overrides and rate limiting
- display filters / global condition callbacks
- subsystem checks
- obfuscation/encryption for file output
- console highlighting and extra output fields

## Practical guidance

For hot paths:

- prefer explicit `ChannelPtr` logging when you want precheck to help
- keep expensive argument computation behind logging macros or `Do` forms
- disable unnecessary output fields
- use `FileBackend` when batching matters
- call `Flush()` only when you truly need a synchronization point

## What logme does not claim

The current implementation is not trying to be:

- fully lock-free
- allocation-free in all formatting modes
- async-signal-safe

It is best understood as an efficient, feature-rich logger with a few carefully
placed early exits and an asynchronous file path.
