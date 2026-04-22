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
```

These hooks matter if the backend participates in:

- JSON configuration
- controlled shutdown
- asynchronous draining
- runtime inspection through the control server

## Integration model

A backend can be attached to any channel and participates in the normal routing
pipeline.
That means it inherits these behaviors automatically:

- channel enable/disable checks
- channel level filtering
- link propagation order
- per-message overrides
- re-entry protection at the channel level

## Thread-safety expectations

Backends may be called from multiple application threads.
The base class does not provide synchronization for backend-specific state, so a
custom backend must protect its own mutable data if concurrent delivery is
possible.

## JSON-configurable custom backends

If you want your custom backend to be configurable from JSON, you need more than
just a `Display()` override:

- a concrete backend type
- a matching `BackendConfig` subclass
- `CreateConfig()` / `ApplyConfig()` implementations
- a factory path from backend type string to your backend object

The built-in `Backend::Create()` currently knows only the built-in backend type
names. So out-of-tree backends need an integration point in your build or fork.

## Example

The test suite contains a good minimal reference backend:
[TestBackend](https://github.com/efmsoft/logme/raw/main/tests/Common/TestBackend.h)

It is intentionally simple and demonstrates the core pattern for collecting
formatted output in memory.
