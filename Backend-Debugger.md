# DebugBackend

`DebugBackend` writes formatted log records to the operating system debugger output. It is useful when the program runs under an IDE or when a debugger-output viewer is attached, and you want log messages to be visible there without touching `stdout`, `stderr`, or log files.

## How it works

The implementation is intentionally small. `DebugBackend::Display()` formats the record through the usual channel formatting path:

```cpp
context.Apply(Owner, Owner->GetFlags(), nc)
```

On Windows, the resulting text is passed to `OutputDebugStringA()`. There is no queue, no retry logic, no separate formatting dialect, and no special debugger-only message model. The backend receives the same already accepted log record as other backends and sends the formatted text to the Windows debug output stream.

## Where messages appear

The “debug output” is not a console window. On Windows, messages can be viewed by tools that listen to `OutputDebugString`, for example Visual Studio's Output window while debugging, Sysinternals DebugView, or another attached debugger/debug-output viewer.

If no suitable listener is attached, the message is still sent to the OS debug-output mechanism, but the user will normally not see it anywhere.

## Platform behavior

This backend is meaningful only on Windows in the current implementation. The call to `OutputDebugStringA()` is compiled under `_WIN32`. On non-Windows platforms the backend does not emit a message; the implementation only suppresses the unused parameter warning.

So it should not be documented as a portable debugger backend. Portable visible output is the job of `ConsoleBackend`; `DebugBackend` is specifically the Windows debugger-output backend.

## Default channel

The default channel is created in `Logger::CreateDefaultChannelLayout()`. Current behavior is:

- `ConsoleBackend` is always attached to the default channel.
- `DebugBackend` is also attached to the default channel in `_DEBUG` builds.
- Release builds do not attach `DebugBackend` automatically.

This means a typical Windows debug build writes default-channel messages both to the console and to the debugger output. A release build writes to the console only, unless configuration or code explicitly attaches a debugger backend.

User-created channels do not automatically get `DebugBackend`; they need an explicit backend or a route/link to a channel that has one.

## Configuration

The backend factory recognizes the type name `DebugBackend`, so it can be created explicitly from configuration. Creating the backend does not remove the platform limitation: outside Windows it still has no useful output destination in the current code.
