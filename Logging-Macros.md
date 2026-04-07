# Logging Macros

The `logme` library provides a flexible set of logging macros designed to support both classic *printf-style* formatting and modern `std::format` syntax.

```cpp
// This call produces the following string: Example showing how to use it
fLogmeI("Example showing how to {}", "use it"); 
```

![Macro Scheme](logging_macro_scheme.png)

There are **two main macro families**:

- `LogmeX` — C-style formatting (`%` specifiers)
- `fLogmeX` — `std::format` formatting (`{}` placeholders)

Where `X` defines the log level:

| Letter | Level |
|--------|-------|
| D | Debug |
| I | Info |
| W | Warning |
| E | Error |
| C | Critical |

---


## Basic Usage

If the macro is called **with a format string**, it immediately emits a log message:

```cpp
LogmeI("value is %i", 23);
LogmeD("hello world");

fLogmeI("value is {}", 23);
fLogmeD("hello world");
```

Example with optional parameters but without a format string:

```cpp
LogmeI(CH, Subsys, Ovr) << "value = " << v;
```


If the macro is called **without a message format string** (while optional Channel / Subsystem / Override parameters may still be provided), it returns a stream object:

```cpp
LogmeI() << "value is " << 23;
LogmeD() << "hello world";
```

---

## Optional Parameters

Each logging macro may accept up to **three optional parameters before the message**:

1. Channel (ID or smart pointer)
2. Subsystem ID
3. Override object

General form:

```
LogmeX([channel], [subsystem], [override], message...)
fLogmeX([channel], [subsystem], [override], message...)
```

Any of the first three parameters may be omitted, but when present they **must appear in this order**.

---

## Channels

A channel controls where the message is delivered.

You may specify:

- Channel ID
- Smart pointer to a channel

If a channel is explicitly provided, the message is sent directly to it.

If omitted:

1. Thread channel is used (see `LogmeThreadChannel`)
2. Otherwise the default channel is used

The default channel is resolved by name `CH` (without global scope).  
This allows redefining the default channel per-class by declaring a member named `CH`.

> Note: this may break logging from static methods because `this` is required.
> For such cases, use macros ending with `g` (global scope), e.g. `LogmeIg`.

Using a smart pointer is slightly faster because it avoids channel lookup by ID.

```cpp
Logme::ID net{"net"};
auto netCh = Logme::Instance->CreateChannel(net);

LogmeI(net) << "Connected";
LogmeI(netCh) << "Connected (ChannelPtr)";
```

---


## g suffix

Normally, when no explicit channel is provided, logme resolves the default channel by name `CH` (without `::`).
This makes it possible to override the default channel per class by declaring a member named `CH`.

However, this may break logging from **static methods**, because a non-static member `CH` requires `this`.

Use macros ending with `g` to force **global-scope** default channel lookup and avoid the need for `this`:

```cpp
class Client
{
public:
  void Connect()
  {
    LogmeI() << "Connecting...";
  }

  static void ConnectStatic()
  {
    // Use the global default channel (avoids class-member CH resolution).
    LogmeIg() << "Connecting (static)...";
  }

private:
  // Optional per-instance default channel override.
  // If such a member exists, plain LogmeI() inside non-static methods may bind to it.
  Logme::ID CH{"net"};
};
```

## Subsystems

Subsystem IDs allow grouping messages.

Subsystems can be dynamically enabled or disabled at runtime, making it possible to control log verbosity per logical component.

```cpp
LOGME_SUBSYSTEM(subA, "subA");

LogmeD(subA, "test");
```

---

## Overrides

Overrides allow temporary modification of output behavior for a single message.

Typical use case: suppressing channel linking for a specific record.

Example:

```cpp
Logme::Override ovr;
ovr.Add.DisableLink = true;

LogmeI(ovr, "Establishing connection");
```

This prevents duplication into linked channels for this message only.

For one-time and rate-limited override scopes (global per call-site, per object instance, and per function invocation), see [[Override Scopes|Override-Scopes]].

---

## Format Style

### LogmeX (printf-style)

Uses classic C formatting:

```cpp
LogmeI("value is %i", 23);
```

### fLogmeX (std::format)

Uses `std::format` syntax:

```cpp
fLogmeI("value is {}", 23);
```

All standard `{}` format specifiers are supported.

---

## Summary

- `LogmeX` → `%` formatting
- `fLogmeX` → `{}` formatting (`std::format`)
- Optional parameters: Channel, Subsystem, Override
- Empty call returns stream
- `g` suffix avoids class-member `CH` lookup
- Subsystems control verbosity
- Overrides customize per-message behavior
