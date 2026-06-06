# File Backend

`FileBackend` is logme’s high-throughput disk backend.
Unlike `BufferBackend`, it uses an internal queue plus a shared file-manager
thread to batch writes asynchronously.

## Execution model

When a record reaches the backend:

1. the owner channel formats it
2. optional per-record obfuscation is applied
3. the bytes are appended to an internal `BufferQueue`
4. a flush is scheduled immediately or after a short delay
5. the file-manager thread publishes ready buffers and writes them to disk

This design keeps the hot path relatively small while allowing batched writes.

## Queueing and flushing

Important implementation details:

- internal queue buffer size: 256 KiB
- hard limit of queue buffers: 128
- default queue-size pressure threshold: 96 buffers / about 24 MiB
- scheduled flush delay: 100 ms (`FLUSH_AFTER`)
- `Flush()` waits until `QueuedBytes == 0`

Flushes are triggered when:

- enough queued data accumulates
- the first record in an empty queue starts a timer
- the channel/backend is explicitly flushed or frozen
- shutdown processing drains the remaining queue

## Rotation and retention

The backend supports two separate mechanisms:

### Size truncation

`max-size` limits the physical file size. It accepts either a plain byte count or the common byte-size syntax documented in [Utility Helpers](Utility-Helpers).
Before writing a batch, the backend truncates the file to the configured size if
needed.

### Daily rotation

If `rotation` is set to `daily`, the backend starts a new part when the day
changes.
In this mode append is forced on internally.

### Part cleanup

`max-parts` controls cleanup of matching file parts after a part change.
The backend builds a regex from the file-name template and removes older parts
beyond the configured limit.

## Paths and templates

The configured `file` value goes through `ProcessTemplate()`.
If the resulting path is relative, it is resolved against the logger’s home
directory.
Missing parent directories are created automatically.

## Obfuscation / encryption

If the logger has an obfuscation key configured, `FileBackend` encrypts each
record before queueing/writing it.
If no key is configured, the backend writes plain text.

## Delivery guarantees and failure mode

A few practical points based on the implementation:

- logging calls enqueue data; they do not synchronously write every record
- `Flush()` provides the explicit synchronization point when the caller needs it
- queue append failure drops the new bytes for that record
- write failures are counted internally; the backend does not throw exceptions

## Operational interaction with the watchdog

The directory-size watchdog consults the file manager to avoid deleting files
that are currently in use by registered `FileBackend` instances.
That makes the watchdog and file backend complementary rather than competing
mechanisms.
