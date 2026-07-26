# File Backend

`FileBackend` is logme’s high-throughput disk backend.
Unlike `BufferBackend`, it uses an internal queue plus a shared file-manager
thread to batch writes asynchronously.

## Execution model

When a record reaches the backend:

1. the owner channel formats it;
2. optional per-record obfuscation is applied;
3. the bytes are appended to an internal `BufferQueue`;
4. a flush is scheduled immediately or after a short delay;
5. the file-manager thread publishes ready buffers and writes them to disk.

This design keeps the hot path relatively small while allowing batched writes.

## Queueing and flushing

Important implementation details:

- internal queue buffer size: 256 KiB;
- hard limit of queue buffers: 128;
- default queue-size pressure threshold: 96 buffers / about 24 MiB;
- scheduled flush delay: 100 ms (`FLUSH_AFTER`);
- `Flush()` waits until `QueuedBytes == 0`.

Flushes are triggered when:

- enough queued data accumulates;
- the first record in an empty queue starts a timer;
- the channel/backend is explicitly flushed or frozen;
- shutdown processing drains the remaining queue.

The queue tracks first-write timestamps for ready and current buffers so the file manager can preserve flush deadlines without scanning expensive paths on every cycle.

## Lifecycle policy

`FileBackend` supports a full file lifecycle policy:

- active-file size limit;
- size-limit behavior: truncate or rotate;
- time rotation: hourly, daily, weekly, monthly;
- archive naming with `{index}`, `{date}`, and `{datetime}`;
- startup archive-index recovery;
- archive retention by file count, age, and total size;
- optional gzip compression for completed archives;
- lifecycle counters when `FILE_ENABLE_COUNTERS` is enabled.

See [File Rotation & Retention](File-Rotation) for the full configuration model.

## Size limit

`max-size` limits the active file size. By default, it preserves the historical behavior and truncates the active file when the limit is exceeded:

```json
{
  "type": "FileBackend",
  "file": "logs/app.log",
  "max-size": "100Mb",
  "on-size-limit": "truncate"
}
```

To rotate instead, use `on-size-limit: "rotate"` and an `archive` pattern containing `{index}`:

```json
{
  "type": "FileBackend",
  "file": "logs/app.log",
  "max-size": "100Mb",
  "on-size-limit": "rotate",
  "archive": "logs/archive/app.{index}.log"
}
```

## Time rotation

`rotation` accepts `none`, `off`, `disabled`, `hourly`, `daily`, `weekly`, and `monthly`.

```json
{
  "type": "FileBackend",
  "file": "logs/app.log",
  "rotation": "daily",
  "archive": "logs/archive/app.{date}.{index}.log"
}
```

The old `daily` mode remains compatible. When time rotation is disabled, the hot path does not compute time-period boundaries.

## Retention and compression

Retention applies to completed archive files, not to the active file.

```json
{
  "type": "FileBackend",
  "file": "logs/app.log",
  "archive": "logs/archive/app.{date}.{index}.log",
  "retention": {
    "max-files": 14,
    "max-age": "30d",
    "max-total-size": "2Gb",
    "clean-on-start": true
  },
  "compression": "gz"
}
```

`max-parts` remains a legacy alias for `retention.max-files`.

Gzip compression is submitted only for completed archives. The active file is not compressed. If logme is built without zlib support, gzip configuration is accepted but has no effect.

## Lifecycle counters

When `FILE_ENABLE_COUNTERS` is enabled, `FileBackend::GetCounters()` includes lifecycle counters:

- `SizeLimitCompletionCalls`;
- `TimeLimitCompletionCalls`;
- `ArchivedFiles`;
- `CompressionSubmitCalls`;
- `RetentionRuns`.

These counters are updated only on completion, retention, or compression paths. They do not add retention or filesystem work to normal appends.

## Paths and templates

The configured `file` and `archive` values go through logme path/template handling.
If the resulting path is relative, it is resolved against the logger’s home
directory.
Missing parent directories are created automatically when possible.

Archive names skip existing `.log` and `.log.gz` files to avoid overwriting previous runs.

## Obfuscation / encryption

If the logger has an obfuscation key configured, `FileBackend` encrypts each
record before queueing/writing it.
If no key is configured, the backend writes plain text.

## Runtime profiling

The on-demand `logstat` profiler can separate application-generated file output from the behavior of the asynchronous file worker.

Use backend-output attribution to find the source statements that feed file logging:

```bash
logmectl -p 7791 logstat outputs \
  --backend FileBackend \
  --sort records \
  --limit 30
```

Use the file-runtime report to inspect queue acceptance, batching, completed writes, errors, and dropped data:

```bash
logmectl -p 7791 logstat files --sort written-bytes --limit 30
logmectl -p 7791 logstat files --sort batches --limit 30
logmectl -p 7791 logstat files --sort errors --limit 30
logmectl -p 7791 logstat files --sort dropped-bytes --limit 30
```

See [Log Source Profiling](Log-Source-Profiling) for the complete workflow and interpretation rules.

## Delivery guarantees and failure mode

A few practical points based on the implementation:

- logging calls enqueue data; they do not synchronously write every record;
- `Flush()` provides the explicit synchronization point when the caller needs it;
- queue append failure drops the new bytes for that record;
- write failures are counted internally; the backend does not throw exceptions;
- rotation failure is best-effort: if an archive directory cannot be created or the active file cannot be moved, the backend reopens the active file in append mode and keeps logging when possible.

## Operational interaction with the watchdog

The directory-size watchdog consults the file manager to avoid deleting files
that are currently in use by registered `FileBackend` instances.
That makes the watchdog and file backend complementary rather than competing
mechanisms.
