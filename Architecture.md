# Architecture

logme is built around a small number of runtime objects, but the important part is not the list of those objects. The important part is where the library spends work and where it deliberately avoids it. A log call may be dropped before user arguments are evaluated, it may be filtered at logger level, it may be routed through a linked channel, and only after that does a backend write, buffer, forward, or store the record.

This page describes the architecture as it is visible in the current source code: `Logger.cpp`, `Channel.cpp`, `Context.cpp`, `Detail/Precheck.h`, `OutputFlags.cpp`, and the built-in backend implementations.

## Runtime objects

`Logger` is the central owner. The global `Logme::Instance` is constructed as `std::make_shared<Logger>()`; the `Logger` constructor immediately calls `CreateDefaultChannelLayout()` and then sets the home directory to the executable path. That default layout is not theoretical: in the current code the default channel is created with an empty name, default `OutputFlags`, and `DEFAULT_LEVEL`. It receives a `ConsoleBackend` in all builds and a `DebugBackend` only in `_DEBUG` builds.

A `Channel` is a routing and formatting node. It has its own enabled flag, level filter, output flags, optional display filter, optional link, shortener rules, thread-name data, and a list of backends. A channel is considered active when it is linked or when it is enabled and has at least one backend. This matters because the precheck code can use that state to skip later work.

A `Backend` is an output sink attached to a channel. The built-in factory in `Backend::Create()` recognizes these type ids:

- `BufferBackend`
- `RingBufferBackend`
- `ConsoleBackend`
- `DebugBackend`
- `FileBackend`
- `SharedFileBackend`

The backend constructor receives the owning channel pointer. Configuration does not call random convenience constructors; for example `FileBackend` has `FileBackend(ChannelPtr owner)`, and the file name is supplied later through `FileBackendConfig::Parse()` / `ApplyConfig()` or by calling `CreateLog()` yourself.

`Context` represents one log record while it is being processed. It stores severity, channel id, subsystem id, method, source file, line number, text buffer, optional procedure-duration callback, optional override, and cached formatted output. `Context::Apply()` is the place where a record becomes text, JSON, or XML.

## From macro call to output

A normal call starts in a macro, but the real work is split across several layers. First, compile-time activation may make the macro inert. Then the macro checks `Logger::Condition()`. The default condition always returns `true`, but it can be replaced with `Logger::SetCondition()`.

After that, some calls can use the precheck helpers from `Detail/Precheck.h`. This is intentionally limited. `WouldLogFirst()` can cheaply check an explicit `ChannelPtr` argument: for non-error messages it verifies that the channel exists, that the level passes the channel filter, and that the channel is active. For `Error` and `Critical` levels it returns `true` when an error channel is configured, because the message may still need to be duplicated there. If the first optional argument is not something precheck understands, logme falls back to normal evaluation.

Only after these early checks does dispatch construct a `Context`. Then `Logger::DoLog()` applies logger-level policy: override repetition limits, thread override, thread channel, subsystem filters, initial channel lookup, and error-channel logic. If the target channel cannot accept the record and the record is below error level, the call returns. For error-level records, the configured error channel may keep the call alive even when the original channel is not active.

Finally `Channel::Display()` takes over. The channel checks shutdown, increments its access counter, locks its data, verifies that the channel is enabled, applies the re-entry guard, runs the optional display filter, applies the level filter, processes the link if present and not suppressed by `DisableLink`, and then iterates over the attached backends. Frozen backends are skipped.

## Channel links are not backend fan-out

A channel can write to many backends, but linking is a different mechanism. `Channel::AddLink()` stores either a `SafeID` or a direct `ChannelPtr`. During `Channel::Display()` the linked channel is processed before the current channel's own backends. The lock is released before resolving and calling the linked channel; the comment in the code explicitly notes that `Owner->GetChannel()` and `ch->Display()` must be called without the channel lock.

The linked channel receives the same logical context, but formatting is not simply copied as already-built bytes. Before routing to the linked channel, the current channel applies the context with its own flags. Later the linked channel can apply its own flags again when its backends ask for output. This is why routing is channel-oriented, not just “write this string to another sink”.

`DisableLink` is the per-record escape hatch. It is part of `OutputFlags`, and overrides can add it for one message. `Channel::Display()` checks `(Link || LinkTo) && !flags.DisableLink` before forwarding.

The re-entry guard is also important. It prevents recursive display on the same channel from becoming an infinite loop. This does not make arbitrary routing graphs “ordered queues”; it simply prevents one channel from recursively re-entering itself in the same thread.

## Formatting is cached per context

Backends do not manually rebuild timestamps, prefixes, source locations, or structured fields. They call `context.Apply(owner, owner->GetFlags(), nc)` or equivalent. `Context::Apply()` checks the applied flag value and may reuse `LastData` / `LastLen` when the same flag set is requested again. That is why multiple backends with identical output flags do not necessarily multiply all formatting work.

Text output, JSON output, and XML output are all implemented in `Context.cpp`. JSON and XML are record-oriented: JSON mode produces one object; XML mode produces one `<event>` element. The code does not maintain a global JSON array or a single XML document while the application is running.

`OutputFlags` also contain a few bits that are not ordinary “print this field” settings. `Highlight` and `Console` are meaningful to the console backend. `DisableLink` affects routing. `ProcPrint` and `ProcPrintIn` are procedure-internal flags used while function tracing prints call/return information.

## Backend responsibilities

The built-in backends are deliberately different.

`ConsoleBackend` handles stdout/stderr selection, color, VT mode, redirected streams, and async console delivery through the console manager. The default channel gets this backend automatically.

`FileBackend` is much more than “open file and write”. It has its own `BufferQueue`, delayed flush scheduling, pressure-based immediate flushes, daily rotation support, `max-parts` cleanup, optional append mode, optional truncation to `max-size`, obfuscation support, counters, and integration with the `FileManagerFactory` worker.

`DebugBackend` is added to the default channel only in `_DEBUG` builds. On Windows it writes to the debugger output mechanism; on non-Windows platforms the implementation is effectively a no-op.

`BufferBackend` and `RingBufferBackend` are memory-oriented sinks. They are useful when records must be captured before the final destination is known, for example while an HTTP connection is being accepted but the host name needed for the log file name is not known yet.

## Configuration path

When JSON support is enabled, `Logger::LoadConfiguration()` parses the requested section and then processes control configuration, structured field names, named output flags, channels, subsystems, and home-directory settings. It creates channel objects first, applies backend configs, then replaces the active channel set. If no default channel is provided by configuration, `CreateDefaultChannelLayout(false)` recreates the standard default channel.

This replacement behavior matters: loading a configuration is not just adding new outputs to the existing graph. It constructs a new channel set and then swaps it in, while preserving the library's ability to fall back to the default console channel when necessary.

## Error channel

The error channel is not a separate logging subsystem. It is a named channel stored in `Logger::ErrorChannel`. When `Logger::DoLog()` handles a record with level `LEVEL_ERROR` or higher, and the original channel is not already the error channel, it looks up the configured channel and calls `Display()` on it. Before doing so it adds `DisableLink` to a temporary override to avoid link propagation from the error-channel copy.

This means the error channel receives a second delivery of the same logical record. It is not a fallback backend and it does not bypass subsystem filtering. Subsystem checks happen before the initial channel is selected.

## Shutdown and freezing

Shutdown is explicit. `Logger::Shutdown()` stops the control server, deletes channels, and sets `ShutdownCalled`. Channels and backends check this flag in several places. Removing a backend freezes it first; freezing tells a backend to stop accepting new records and flush or shut down according to its own implementation. FileBackend, for example, sets its shutdown flag and requests a flush.

This is one reason the ownership model matters. Channels own backend lists, but backends also carry their owner channel pointer. `Logger::DeleteAllChannels()` first removes backends and links before clearing the channel map, which prevents stale cycles from keeping objects alive.
