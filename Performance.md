# Performance

Performance is one of the main design goals of logme. The important point is that logme is not fast only when a message is actually written. It is also optimized for the common production case where detailed logging exists in the source code but is disabled, filtered out, or routed only when diagnostics are required.

These [logbench](https://github.com/efmsoft/logbench) results are for `fmt-build` on Windows (MSVC, Release x64) with an integer payload and direct console output. Each value is the median number of logging calls across three 10-second runs. Higher values are better.

Timing excludes the 100 ms warmup and the final queue drain. See the [benchmark article](https://github.com/efmsoft/logbench/blob/main/docs/article.md) for the methodology.

| Library | null | file | console | file+console |
|---|---:|---:|---:|---:|
| logme (fmt) | 1,333,866,496 | 51,958,784 | 165,888 | 168,960 |
| logme (cpp) | 1,177,847,808 | 13,733,888 | 176,128 | 161,792 |
| logme (c) | 1,159,817,216 | 120,903,680 | 165,888 | 153,600 |
| spdlog (fmt) | 184,524,800 | 41,118,720 | 171,008 | 173,056 |
| quill (fmt) | 160,169,984 | 113,938,432 | 171,008 | 175,104 |
| easylogging++ (cpp) | 11,438,080 | 919,552 | 178,176 | 87,040 |
| plog (c) | 11,108,352 | 1,022,976 | 86,016 | 175,104 |
| plog (cpp) | 10,880,000 | 986,112 | 149,504 | 164,864 |
| boost.log (cpp) | 5,999,616 | 7,841,792 | 148,480 | 40,960 |
| g3log (c) | 4,639,744 | 4,536,320 | 50,176 | 52,224 |
| g3log (cpp) | 4,124,672 | 4,153,344 | 48,128 | 49,152 |

## What the numbers show

The `null` test produces no output. All three logme frontends exceeded one billion calls per run. The `fmt` frontend led with 1.33 billion, followed by C++ streams at 1.18 billion and C-style formatting at 1.16 billion. The next fastest was spdlog at 184.5 million.

For `file`, logme (c) handled 120.9 million calls per run, 6.1% more than Quill at 113.9 million. Both formatted each message on the calling thread and wrote to the file asynchronously. The file-only test set logme's queue limit to 192 buffers.

To check delivery, we ran separate file tests with `--cycles=120903680` for logme (c) and `--cycles=113938432` for Quill. Both files contained exactly one line per call, with consecutive message numbers starting at 1.

With direct console output, six variants clustered between 165,888 and 178,176 calls per run in `console`. Small differences in `console` and `file+console` may reflect variation between runs. The medians alone cannot establish a reliable ranking among closely matched results.

## Why logme is fast

logme's performance is not based on a single benchmark shortcut. Several mechanisms work together.

### Compile-time removal

When `_LOGME_ACTIVE` is false, the macros compile to an inert branch. No logging work is performed at runtime because the call site is effectively removed.

### Early runtime precheck

For calls that provide an explicit `ChannelPtr`, and for `Do` macros that can resolve the channel before preparation code runs, `Detail/Precheck.h` can reject the call before expensive user expressions are evaluated.

This does not mean that every disabled log call is magically free. It means that hot paths can be written so that filtering happens before formatting and before expensive argument preparation.

### Call-site caching

Macros use a static `ContextCache` per call site. This reduces repeated setup work for metadata, formatting state, and context preparation. A logging call that is executed many times does not have to rediscover the same static information on every iteration.

### Multiple formatting paths

logme supports C-style formatting, C++ stream-style output, and optional `{}` formatting through the configured format backend. These modes have different costs, and the benchmark reports them separately instead of hiding the difference behind one generic number.

### Asynchronous file output

`FileBackend` batches data through `BufferQueue` and a shared file-manager thread. This avoids forcing every producer thread to synchronously perform physical file I/O for every line.

### Runtime routing without permanent noise

The channel/subsystem/backend model allows expensive diagnostics to exist in the code but remain inactive until a specific channel or subsystem is enabled. This is one of logme's core production use cases: detailed logs are available on demand without permanently increasing output volume.

## Profiling logging overhead in a running process

A CPU or I/O profiler can show that time is spent in `FileBackend`, queue synchronization, formatting, or operating-system write calls. It normally cannot identify which source statements caused that work.

The on-demand `logstat` profiler fills that gap:

```bash
logmectl -p 7791 logstat start

# Reproduce the workload.

logmectl -p 7791 logstat stop
logmectl -p 7791 logstat outputs --backend FileBackend --sort bytes --limit 30
logmectl -p 7791 logstat outputs --backend FileBackend --sort records --limit 30
```

This separates two different performance problems:

- a small number of large records or payload dumps;
- a very large number of small records that spend CPU on formatting, queueing, synchronization, and worker wakeups.

Collection is disabled by default. While disabled, the profiler performs no call-site registration, counter updates, locking, allocation, time queries, or metadata copying. For an already accepted record, the source-site and built-in backend paths add a relaxed atomic pointer load and a normally predicted null branch. Calls rejected by the existing early filters do not reach those checks.

See [Log Source Profiling](Log-Source-Profiling) for backend fan-out, asynchronous file-worker statistics, result interpretation, and the full idle-versus-load workflow.

## What adds overhead

The following features are intentionally optional because they have a cost:

- `std::format` formatting
- C++ stream message construction when output is actually produced
- per-message overrides and rate limiting
- display filters and global condition callbacks
- subsystem checks
- file-output obfuscation
- console highlighting and extra output fields

## Practical guidance

For hot paths:

- keep expensive argument computation inside logging macros or `Do` forms
- prefer explicit `ChannelPtr` logging when you want early precheck to help
- use C-style logging for the lowest active formatting overhead
- use stream-style logging when readability and incremental construction matter more than raw active-output throughput
- disable unnecessary output fields
- use `FileBackend` when batching matters
- call `Flush()` only when you truly need a synchronization point

## What logme does not claim

logme is not presented as:

- fully lock-free
- allocation-free in all formatting modes
- async-signal-safe
- faster than the console or the operating system's I/O path

The benchmark should be read as a reproducible measurement of the tested scenarios, not as a universal promise for every application. The important design goal is more practical: keep detailed logging cheap enough that it can remain available in production and be enabled only when needed.
