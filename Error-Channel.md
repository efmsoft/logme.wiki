# Error Channel

The error channel is a named channel that receives an additional copy of `Error` and `Critical` records. It is implemented in `Logger::DoLog()`, not as a special backend type and not as an automatic link from every channel.

The current logger stores the configured name in `Logger::ErrorChannel`. You set it with one of the `SetErrorChannel()` overloads:

```cpp
Logme::Instance->SetErrorChannel("errors");
```

or with an `ID` created by `LOGME_CHANNEL`:

```cpp
LOGME_CHANNEL(ECH, "errors");
Logme::Instance->SetErrorChannel(ECH);
```

## What happens at runtime

When `Logger::DoLog()` processes a record, it first applies normal logger-level checks such as override repetition limits and subsystem filters. It then resolves the original target channel.

The original channel is displayed first. After that, if the record level is `LEVEL_ERROR` or higher, the logger checks whether an error channel name is configured. If it is, and the original channel is not already that channel, the logger looks up the error channel and calls `Display()` on it with the same context.

Before calling the error channel, the logger creates a temporary override and adds `DisableLink`. This prevents the error-channel copy from continuing through the error channel's link.

So the error channel is a second delivery path for the same logical record:

```text
original channel -> original channel backends
               \
                -> error channel backends, with DisableLink
```

## What it does not do

The error channel does not bypass subsystem filtering. Subsystem checks happen before original channel delivery and before the error-channel copy.

It does not replace the original channel. If the original channel accepts the record, it still writes to its own backends.

It is not the same as `Channel::AddLink()`. Links are channel topology; the error channel is logger-level duplication for error severity.

It is not a backend. You still need to create a normal channel and attach normal backends to it.

## Interaction with inactive channels

The precheck code treats error levels specially: if an error channel is configured, `WouldLog()` returns true for `Error` / `Critical` before checking whether the explicit channel is active. `Logger::DoLog()` has similar logic after resolving the channel.

This is intentional. An error record may still be useful even when the original channel has no active backend. But that does not mean every disabled policy is ignored: subsystem filters and repetition limits can still drop the record before the error channel is reached.

## Creating an error channel in C++

The backend examples must follow real constructors. `FileBackend` does not have a constructor that accepts `(channel, "file.log")`. The current constructor is `FileBackend(ChannelPtr owner)`, and the file is opened with `CreateLog()` or via `ApplyConfig()`.

A direct C++ setup looks like this:

```cpp
LOGME_CHANNEL(ECH, "errors");

auto errors = Logme::Instance->CreateChannel(ECH);

auto file = std::make_shared<Logme::FileBackend>(errors);
file->CreateLog("errors.log");
errors->AddBackend(file);

Logme::Instance->SetErrorChannel(ECH);
```

This creates a normal channel named `errors`, attaches a real file backend to it, opens `errors.log`, and tells the logger to duplicate error-level records to that channel.

In production code, JSON configuration is usually cleaner because it lets the same backend config path handle append mode, rotation, size limit, and file name templates.

## JSON configuration example

A file-based error channel can be configured like any other channel:

```json
{
  "flags": {
    "error-file": {
      "timestamp": "local",
      "signature": true,
      "method": true,
      "channel": true,
      "subsystem": true,
      "format": "text",
      "eol": true
    }
  },
  "channels": [
    {
      "name": "errors",
      "flags": "error-file",
      "level": "error",
      "backends": [
        {
          "type": "FileBackend",
          "file": "errors-%DATE%.log",
          "append": true,
          "rotation": "daily",
          "max-parts": 14,
          "max-size": "64Mb"
        }
      ]
    }
  ]
}
```

The JSON parser creates the channel, creates `FileBackend(errors)`, parses `FileBackendConfig`, applies it, and adds the backend to the channel. The error-channel name itself is set by code through `SetErrorChannel()` in the current public API.

## Choosing backends

A file backend is the usual choice for an error channel because it gives a separate chronological stream of failures. That stream can use daily rotation, `max-parts`, truncation by `max-size`, obfuscation, and the normal asynchronous file flushing path.

A console backend can be useful during development, but be careful when the normal channel also writes to console. You may see the same error twice, once through the original channel and once through the error channel.

A debug backend is useful only in Windows debugging scenarios. In `_DEBUG` builds the default channel already receives a `DebugBackend` by default; on non-Windows platforms the debug backend is effectively a no-op.

A buffer or ring-buffer backend can be useful when errors must be inspected later by code instead of immediately written somewhere.

## Recommended pattern

Use the error channel for central aggregation of failures, not for every warning or diagnostic message. Keep its flags stable and its backend simple enough to survive failure scenarios. If the error channel writes to a file, prefer a separate file name and do not link it to the main channel unless you have a very specific reason.

The implementation already disables links for the duplicated error copy. That is a good hint about the intended design: the error channel should collect errors, not become another routing hub.
