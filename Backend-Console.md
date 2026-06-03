# Console Backend

The console backend writes log records to the process console or to redirected
standard streams. It supports the traditional synchronous path and an asynchronous
path coordinated by a process-wide console manager.

Features:

- Automatic severity-based coloring
- ANSI escape sequence support
- Cross-platform behavior (Linux / Windows)
- Optional asynchronous console output
- Preserved ordering when synchronous and asynchronous console records are mixed
- Redirected `stdout` / `stderr` handling

On Windows, ANSI output is enabled using VT processing when supported.

---

## Synchronous mode

In synchronous mode, a console record is written before the logging call returns.
This is the simplest behavior and is useful for small command-line tools, tests,
and diagnostic output where the producer must see console output immediately.

---

## Asynchronous mode

In asynchronous mode, console records are pushed to a shared queue and then
written by the console manager. The manager owns the actual write side for
console output, so multiple console backends do not race each other and do not
write interleaved fragments.

The append side is intentionally small: while the normal channel display lock is
already held, the backend only creates a queue record and wakes the manager. The
manager later consumes queued records in batches and performs formatting,
coloring, and writing.

---

## Mixing synchronous and asynchronous console output

A process may contain both synchronous and asynchronous `ConsoleBackend` users.
Writing the synchronous message directly to the terminal would break ordering:
an older asynchronous message could still be waiting in the queue while a newer
synchronous message is printed immediately.

To avoid that, synchronous console output is coordinated with the same manager
when asynchronous console mode is active. The synchronous record is pushed
through the manager and flushed with waiting semantics. This preserves the order
of console messages according to the order in which they enter the console
pipeline.

---

## Redirected stdout and stderr

When `stdout` or `stderr` is redirected to a file, console output may be routed
through file-backend style handling for the corresponding stream. This keeps the
console code path useful for command-line tools while avoiding unnecessary
terminal-specific work when the stream is not a terminal.

The two streams are still coordinated by the manager so that relative ordering is
not lost when both are used by the same process.

---

## Queue limits and overflow policy

Console queue settings are process-wide, not properties of a single
`ConsoleBackend` instance. Configure them through the public static
`ConsoleBackend` functions:

```cpp
Logme::ConsoleBackend::SetQueueLimits(maxRecords, maxBytes);
Logme::ConsoleBackend::SetOverflowPolicy(Logme::ConsoleOverflowPolicy::BLOCK);
```

Supported overflow policies are:

- `BLOCK` — wait until there is enough room in the queue
- `DROP_NEW` — discard the new record when the queue is full
- `DROP_OLDEST` — discard older queued records to make room for the new one

`BLOCK` preserves data best, but a slow console can slow producer threads.
Dropping policies protect producer latency at the cost of losing console records.

---


## JSON configuration

When console async support is enabled in the build, `ConsoleBackendConfig::Parse()` accepts queue settings from JSON:

```json
{
  "type": "ConsoleBackend",
  "async": true,
  "queue-record-limit": 10000,
  "queue-byte-limit": "16Mb",
  "overflow-policy": "drop-oldest"
}
```

Supported fields:

- `async` — boolean
- `queue-record-limit` — integer maximum number of queued records
- `queue-byte-limit` — integer or size string maximum queued bytes
- `overflow-policy` — `block`, `drop-new`, or `drop-oldest`

The queue is managed by the process-wide console manager. These options are therefore not independent per physical terminal stream.

---

## Coloring

Severity-based coloring is applied by the console write side. This prevents
color escape sequences from different records from being interleaved when several
threads log at the same time.

User-provided ANSI sequences are preserved when VT output is enabled. See also:
[[Console Output|Console-Output]].
