# Custom Backends

logme allows applications and tests to attach custom output sinks by deriving
from `Logme::Backend`.

This page documents the actual contract exposed by `Backend.h` and used by the
built-in backends.

## Minimal contract

A custom backend derives from `Logme::Backend` and must implement:

```cpp
virtual void Display(Context& context) = 0;
```

That is the real virtual interface. The backend does **not** receive a prebuilt
line as a separate argument.

Inside `Display`, a backend typically asks the `Context` to format itself using
its owner channel:

```cpp
int nc = 0;
const char* buffer = context.Apply(Owner, Owner->GetFlags(), nc);
```

`buffer` is the formatted text for this backend/channel combination, and `nc` is
its byte length.

## Optional lifecycle hooks

Custom backends may also override the following when needed:

```cpp
virtual BackendConfigPtr CreateConfig();
virtual bool ApplyConfig(BackendConfigPtr c);
virtual bool IsIdle() const;
virtual void Freeze();
virtual void Flush();
virtual std::string FormatDetails();
virtual std::size_t GetMemoryUsage() const;
```

These hooks matter if the backend participates in:

- JSON configuration
- controlled shutdown
- asynchronous draining
- runtime inspection through the control server
- memory accounting shown by overview/control commands

## Integration model

A backend can be attached to any channel and participates in the normal routing
pipeline.
That means it inherits these behaviors automatically:

- channel enable/disable checks
- channel level filtering
- link propagation order
- per-message overrides
- re-entry protection at the channel level

## Async contract

`Backend` exposes async-related methods, but a custom backend does not become asynchronous automatically.

By default, a backend should treat `SetAsync()`, `IsAsyncSupported()`, and `IsAsyncActive()` as an explicit contract. If the backend has no queue or worker of its own, it should not claim that async mode is active. If it does own a queue, `Freeze()`, `Flush()`, and `IsIdle()` must describe the state of that queue accurately enough for shutdown and runtime-control code.

## Thread-safety expectations

Application threads may reach the same channel concurrently, but normal `Display()` delivery from that channel is serialized by `Channel::DataLock`. A backend therefore does not receive two simultaneous `Display()` calls from its owner channel.

This does **not** make all backend-specific state automatically thread-safe. `Channel::Flush()` copies the backend list under the channel lock and then calls `Backend::Flush()` without holding that lock. A custom backend may also own a worker thread, queue, or other state accessed outside `Display()`. Protect state shared between `Display()`, lifecycle methods, and backend-owned workers as needed.

`Display()` still runs in the application logging path. Avoid long blocking operations unless the backend is explicitly designed for that cost. If the backend needs slow I/O, use a queue and make the lifecycle hooks reflect pending work.

## JSON-configurable custom backends

If you want your custom backend to be configurable from JSON, you need more than
just a `Display()` override:

- a concrete backend type
- a matching `BackendConfig` subclass
- `CreateConfig()` / `ApplyConfig()` implementations
- a factory path from backend type string to your backend object

The built-in `Backend::Create()` currently knows only the built-in backend type
names. So out-of-tree backends need an integration point in your build or fork.

## Minimal inline example

This example shows the essential pattern. The backend asks the context to render itself using the owner channel and then stores the resulting bytes.

```cpp
struct CollectingBackend : public Logme::Backend
{
  std::string Text;

  CollectingBackend(Logme::ChannelPtr owner)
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

The test suite also contains a minimal reference backend:
[TestBackend](https://github.com/efmsoft/logme/raw/main/tests/Common/TestBackend.h)

It is intentionally simple and demonstrates the core pattern for collecting
formatted output in memory.

## What not to do

- Do not log back into the same channel from `Display()`. That can create recursion or unexpected re-entry behavior.
- Do not store the raw `const char*` returned by `context.Apply()` for later use. Copy the bytes while they are valid.
- Do not use a backend as a replacement for channel-level filtering. logme is designed to reject messages before formatting and backend delivery.
- Do not claim async support unless the backend really owns the required queue, worker, flush, and shutdown behavior.
