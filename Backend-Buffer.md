# Buffer Backend

The Buffer backend stores log messages in memory instead of writing them immediately
to an external sink.

## Purpose

The Buffer backend is useful when the final log destination is not known at the
time messages are generated.

A typical example is web request processing, where the log file name depends on
request metadata (such as URL or headers) that becomes available later.

## Behavior

- Messages are accumulated in memory
- No I/O is performed while buffering
- Buffered messages can later be flushed to another backend (typically a file)

## Use Cases

- Deferred log file creation
- Request-scoped logging
- Error-only log persistence
