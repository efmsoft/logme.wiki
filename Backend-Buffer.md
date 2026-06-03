# Buffer Backend

`BufferBackend` stores formatted log output in memory instead of sending it to
an external sink immediately.

This backend is intentionally simple: it owns a contiguous byte buffer and grows
it as needed. No background flushing thread is involved.

## Purpose

Typical uses include:

- request-scoped buffering
- delayed persistence after an error
- tests and diagnostics where in-memory capture is sufficient
- collecting text and later appending it to another `BufferBackend` or sink

## Behavior

Implementation details visible in `BufferBackend.cpp`:

- each record is formatted using the owner channel’s `OutputFlags`
- appended data is kept as a null-terminated byte array
- appending is protected by an internal mutex
- `Clear()` drops the accumulated content
- `Append(BufferBackend&)` copies another buffer’s current contents

## Size limit and policy

The backend supports two configuration knobs:

- `max-size`
- `policy`

Supported policies:

- `STOP_APPENDING` / `stop-appending`  
  Once the size limit is reached, new data is ignored.

- `DELETE_OLDEST` / `delete-oldest`  
  The backend removes complete oldest lines (up to the next `
`) until the new
  record fits. If the new record is larger than the total capacity, it is
  dropped.

Default configuration:

- max size: 4 MiB
- policy: stop appending

## What it is not

`BufferBackend` is not the same thing as the asynchronous queue used by
`FileBackend`.

- `BufferBackend` is a user-visible in-memory sink
- `FileBackend` has its own internal queue and background file-manager thread

Those are separate mechanisms with different purposes.


# Ring Buffer Backend

`RingBufferBackend` is a separate in-memory backend that keeps only the last N formatted records.

It is useful for tests, diagnostics, and recent-history capture where keeping the complete log stream is unnecessary.

## Configuration

`RingBufferBackendConfig::Parse()` supports:

- `max-items` — positive integer number of records to keep

Example:

```json
{
  "type": "RingBufferBackend",
  "max-items": 200
}
```

`max-items` must be greater than zero.
