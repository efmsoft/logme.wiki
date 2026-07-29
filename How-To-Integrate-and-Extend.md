# How to Integrate logme with Application and Platform Code

Use this runbook when log records must leave the normal console/file path and enter application-owned code, a platform service, a shared multi-process file, or a pure C component.

Choose the smallest integration mechanism that matches the destination:

| Need | Recommended mechanism |
|---|---|
| Pure C translation unit | C API |
| Send records to a GUI, test collector, or telemetry bridge | `CallbackBackend` |
| Keep a bounded in-memory text snapshot | `BufferBackend` |
| Keep only the latest N records | `RingBufferBackend` |
| Several processes append to one file | `SharedFileBackend` |
| Send records to Windows Event Log | `WindowsEventLogBackend` |
| Implement a new destination contract | custom `Backend` |

---

## 1. Use logme from pure C code

Include the public C header and use explicit channel/subsystem macro variants:

```c
#include <Logme/LogmeC.h>

int main(void)
{
  LogmeCreateChannel(
    "worker"
    , LOGME_C_ENUM_VALUE(LEVEL_DEBUG)
  );

  LogmeRemoveChannelBackends("worker");
  LogmeAddConsoleBackend("worker", 0);
  LogmeAddFileBackend(
    "worker"
    , "worker.log"
    , 1
    , 8 * 1024 * 1024
    , 0
    , 3
  );

  LogmeI("application started");
  LogmeW_Ch("worker", "worker queue is delayed");
  LogmeE_ChSid("worker", "IO", "write failed: %d", 5);

  LogmeFlushAll();
  LogmeShutdown();
  return 0;
}
```

The C layer supports normal levels, channels, subsystem tags, configuration loading, basic backends, overrides, flush, and shutdown. Stream formatting, RAII helpers, and direct C++ backend construction remain C++-only.

See [C API](C-API) and [C API example](Examples-CApi).

---

## 2. Forward accepted records to application code

Use `CallbackBackend` when the application owns the final destination:

```cpp
#include <cstdio>
#include <memory>

#include <Logme/Backend/CallbackBackend.h>
#include <Logme/Logme.h>

namespace
{
  struct CallbackState
  {
    size_t Count;
  };

  void StoreRecord(
    Logme::Context& context
    , const Logme::ChannelPtr& owner
    , void* userData
  )
  {
    auto state = static_cast<CallbackState*>(userData);

    int nc = 0;
    const char* text = context.Apply(owner, owner->GetFlags(), nc);

    ++state->Count;
    std::printf("callback[%zu]: %.*s\n", state->Count, nc, text);
  }
}

int main()
{
  Logme::ID id{"callback"};
  auto channel = Logme::Instance->CreateChannel(id);

  CallbackState state{};
  auto backend = std::make_shared<Logme::CallbackBackend>(
    channel
    , StoreRecord
    , &state
  );

  channel->AddBackend(backend);
  LogmeI(channel, "record delivered to application code");
  return 0;
}
```

The callback is synchronous. Copy any data that must survive the callback and queue slow work outside the logging path.

JSON can create a `CallbackBackend` object, but it cannot serialize a process-local function pointer or `userData`. Install those from code.

See [Callback Backend](Backend-Callback) and [CallbackBackend example](Examples-CallbackBackend).

---

## 3. Keep a bounded text buffer in memory

Use `BufferBackend` when the application needs one contiguous bounded buffer, for example a diagnostics panel or test result.

```json
{
  "type": "BufferBackend",
  "max-size": "1Mb",
  "policy": "delete-oldest"
}
```

Policies:

- `stop-appending` keeps the first data and stops when full;
- `delete-oldest` keeps newer data by removing complete newline-delimited entries from the beginning of the buffer.

Use `RingBufferBackend` instead when the unit of retention must be complete log records rather than a byte buffer.

See [Buffer Backend](Backend-Buffer).

---

## 4. Keep the latest N complete records

Attach a ring buffer in configuration:

```json
{
  "type": "RingBufferBackend",
  "max-items": 500
}
```

Or add it temporarily at runtime:

```bash
logmectl -p 7791 backend --channel diagnostic --add ring --max-items 500
```

Application code can locate the backend and call `Join()` when it needs the recent history in a normal error report. Reading the ring remains a normal application operation; do not traverse it from a signal handler.

See [Recent-History Capture](Recent-History-Capture) and [Ring Buffer Backend](Backend-RingBuffer).

---

## 5. Let several processes append to one file

Use `SharedFileBackend` only when the shared access pattern is the primary requirement:

```json
{
  "type": "SharedFileBackend",
  "file": "logs/shared.log",
  "max-size": "64Mb",
  "timeout": "2s"
}
```

Each record uses an open/append/close path. This gives up FileBackend batching, archive rotation, retention, compression, and detailed file-worker counters.

For one process that owns the file, prefer `FileBackend`.

See [SharedFileBackend](Backend-SharedFile) and [Production File Logging](How-To-Production-File-Logging).

---

## 6. Write service events to Windows Event Log

Create and configure the backend in code:

```cpp
#include <memory>

#include <Logme/Backend/WindowsEventLogBackend.h>
#include <Logme/Logme.h>

int main()
{
  Logme::ID id{"eventlog"};
  auto channel = Logme::Instance->CreateChannel(id);

  auto config = std::make_shared<Logme::WindowsEventLogBackendConfig>();
  config->Source = "MyService";
  config->EventId = 1000;
  config->Category = 0;
  config->Async = true;

  auto backend = std::make_shared<Logme::WindowsEventLogBackend>(channel);
  backend->ApplyConfig(config);
  channel->AddBackend(backend);

  LogmeI(channel, "service started");
  LogmeE(channel, "service operation failed");

  backend->Flush();
  return 0;
}
```

Equivalent JSON fields are `source`, `event-id`, `category`, and the common `async` field.

The actual write path is Windows-only. On non-Windows targets the backend is build-compatible but does not write Windows events.

See [Windows Event Log Backend](Backend-WindowsEventLog) and [WindowsEventLogBackend example](Examples-WindowsEventLogBackend).

---

## 7. Choose console behavior for tools, services, and containers

For a small command-line tool, synchronous console output is usually the simplest:

```json
{
  "type": "ConsoleBackend",
  "async": false
}
```

For a high-volume service, asynchronous output protects the caller from terminal latency, but the queue policy must be explicit:

```json
{
  "type": "ConsoleBackend",
  "async": true,
  "queue-record-limit": 10000,
  "queue-byte-limit": "16Mb",
  "overflow-policy": "block"
}
```

When stdout or stderr is redirected, logme detects the non-terminal stream and keeps output ordering coordinated. For a long-running service, a production `FileBackend` is usually more controllable than relying only on redirected console output.

See [Console Backend](Backend-Console) and [Console Output](Console-Output).

---

## 8. Implement a custom backend only when built-ins do not fit

The required interface is `Display(Context&)`:

```cpp
struct CollectingBackend : public Logme::Backend
{
  std::string Text;

  explicit CollectingBackend(Logme::ChannelPtr owner)
    : Logme::Backend(owner, "CollectingBackend")
  {
  }

protected:
  void Display(Logme::Context& context) override
  {
    int nc = 0;
    const char* buffer = context.Apply(
      Owner
      , Owner->GetFlags()
      , nc
    );

    if (buffer == nullptr || nc <= 0)
    {
      return;
    }

    Text.append(buffer, static_cast<size_t>(nc));
  }
};
```

A production custom backend must also decide:

- how mutable state is synchronized;
- whether delivery is synchronous or queued;
- what `Flush()`, `Freeze()`, and `IsIdle()` mean;
- how configuration is represented;
- whether runtime inspection needs `FormatDetails()`;
- how the backend type is constructed from JSON.

The built-in factory knows only built-in type names. An out-of-tree JSON-configurable backend therefore needs an application or fork integration point.

See [Custom Backends](Custom-Backends).

---

## 9. Avoid common integration mistakes

- Do not log back into the same channel from `CallbackBackend` or a custom backend.
- Do not retain the raw pointer returned by `Context::Apply()`; copy the bytes.
- Do not perform slow network I/O synchronously in `Display()` unless producer blocking is intentional.
- Do not treat `SharedFileBackend` as a full production rotation backend.
- Do not configure a callback function only in JSON; function pointers are installed by code.
- Do not traverse normal backends from a signal handler.

---

## Reference

- [C API](C-API)
- [Backends](Backends)
- [Callback Backend](Backend-Callback)
- [Buffer Backend](Backend-Buffer)
- [Ring Buffer Backend](Backend-RingBuffer)
- [SharedFileBackend](Backend-SharedFile)
- [Windows Event Log Backend](Backend-WindowsEventLog)
- [Custom Backends](Custom-Backends)
