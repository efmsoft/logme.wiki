# Backends

A backend is the final delivery mechanism for an accepted log record. Channels decide whether a message is accepted and where it is routed. Backends decide what happens next: print it to the console, write it to a file, send it to the Windows debugger output, forward it to an application callback, write it to Windows Event Log, keep it in memory, or append it through a shared-file path.

This is why backends should not be described as interchangeable “output targets”. Some are simple sinks, while others own buffering, flushing, platform-specific behavior, shutdown draining, or queue overflow policy.

## Default channel

The default channel is created by `Logger::CreateDefaultChannelLayout()`. In the current code it always receives a `ConsoleBackend`. In `_DEBUG` builds it also receives a `DebugBackend`.

This detail is important: the default channel is visible out of the box. Ordinary user-created channels do not become visible by magic. They need a backend of their own or a route/link to another channel that has one.

## Built-in backend types

`Backend::Create()` recognizes these built-in backend type names:

- `ConsoleBackend`
- `DebugBackend`
- `FileBackend`
- `SharedFileBackend`
- `BufferBackend`
- `RingBufferBackend`
- `CallbackBackend`
- `WindowsEventLogBackend`

The short version is simple: console for interactive output, file for production logs, debugger for Windows IDE/debugger output, memory backends for temporary or diagnostic storage, callback for application-owned delivery, Windows Event Log for Windows services and enterprise integration, and shared file for special multi-process append scenarios.

## ConsoleBackend

`ConsoleBackend` is the interactive output backend. It writes to `stdout` or `stderr`, supports severity coloring, and can work either synchronously or through the process-wide console manager.

The current console code has quite a lot of operational behavior behind that simple description. It must handle real console output, redirected standard streams, ANSI coloring, `stdout`/`stderr` selection, ordering between synchronous and asynchronous console records, queue limits, and overflow policy in async mode. When standard streams are redirected, console logging may effectively become file-like output, so the backend has to treat that path carefully as well.

Use it for command-line tools, local debugging, development runs, and cases where live human-readable output is more important than durable log storage.

## FileBackend

`FileBackend` is the main production disk backend. It is not just a wrapper around `fwrite()`.

It owns a buffered write pipeline: records are appended into a `BufferQueue`, flushing may be delayed or triggered by pressure, and a file-manager thread performs batched writes. It also supports file-name templates, optional append behavior, max-size truncation, daily rotation, part cleanup, obfuscation, shutdown draining, and counters that make the write pipeline observable.

Use it when logs must survive process exit and when throughput matters.

## SharedFileBackend

`SharedFileBackend` is a different file-oriented backend. Instead of owning a long-lived queue and a managed asynchronous write pipeline, it opens the target file around each write operation, appends one formatted record, and closes the file again.

That design is useful when several processes may need to append to the same physical log file, or when keeping the file open permanently is undesirable. The trade-off is per-message overhead. If a single process owns the log stream and performance matters, `FileBackend` is normally the better choice.

## [CallbackBackend](Backend-Callback)

`CallbackBackend` calls an application-provided function for each accepted record. The callback receives the current `Context`, the owning channel, and an opaque `void*` user pointer. This is useful when the application wants to bridge logme records into its own UI, telemetry pipeline, test collector, or another already-owned delivery mechanism without deriving a full backend class.

The callback is a synchronous backend. If the callback performs slow work, it should queue that work itself instead of blocking the logging path. The callback should also copy formatted data immediately if it calls `Context::Apply()`, because the returned buffer is not a persistent storage object.

`CallbackBackend` can be created by type name and appears in configuration/control paths, but the actual function pointer must be installed by application code. A JSON file can create the backend object, but it cannot serialize a process-local function pointer.

## [WindowsEventLogBackend](Backend-WindowsEventLog)

`WindowsEventLogBackend` writes accepted records to Windows Event Log. It has configurable `Source`, `EventId`, and `Category` fields and maps logme levels to Windows event types: error and critical records become errors, warnings become warnings, and lower levels become informational events.

The backend supports synchronous and asynchronous delivery. In async mode records are copied into a process-local Windows Event Log manager queue and drained by a manager thread. The manager is created only when the first async event-log backend is used and is torn down after the last async event-log backend is removed. During shutdown or fallback paths the backend writes synchronously so records are not stranded in the queue.

On non-Windows platforms the backend remains build-compatible, but the actual Windows Event Log write path is a no-op. Use it for Windows services or deployments where operations teams inspect events through Event Viewer or central Windows event collection.

## DebugBackend

`DebugBackend` sends formatted messages to the Windows debugger output through `OutputDebugStringA()`. In a Windows debug build it is attached to the default channel automatically together with `ConsoleBackend`.

It is not a portable debugger abstraction. On non-Windows platforms the current implementation does not emit anything.

## Memory backends

`BufferBackend` and `RingBufferBackend` keep log data in memory, but they solve different problems.

`BufferBackend` stores formatted text in a byte buffer. Depending on its mode, it can stop appending when full or delete oldest complete lines to make room. This is useful when logging has to start before the final destination is known. A typical example is HTTP request processing: the code may receive a connection and start logging before it knows the host name needed to build the final per-host log file name. The request log can be kept in memory first and flushed into the real file later.

[RingBufferBackend](Backend-RingBuffer) keeps the last N formatted records and can join them into one string. That makes it useful for diagnostics, tests, or [recent-history capture](Recent-History-Capture) where storing the whole log stream would be unnecessary.

## Choosing a backend

For normal applications the usual starting point is the default console channel during development and `FileBackend` for durable production logs. Add `DebugBackend` when Windows debugger output is useful. Use memory backends when the final destination is not known yet or when only recent diagnostic context is needed. Use [CallbackBackend](Backend-Callback) when application code owns the final delivery path. Use [WindowsEventLogBackend](Backend-WindowsEventLog) for Windows service integration. Use `SharedFileBackend` only for the shared-file access pattern it was designed for, not as a faster replacement for `FileBackend`.
