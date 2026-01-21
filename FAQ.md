# FAQ

## Why are my log messages duplicated?

First, make sure that your code is not explicitly logging the same message multiple times.  
If this is not the case, the most common reason is **channel linking combined with shared backends**.

If a channel is linked to another channel, and **both channels have the same backend**
(for example `ConsoleBackend`), the message will be routed through both paths and printed
multiple times.

Example:

```cpp
Logme::ID chId{"test"};
auto ch = Logme::Instance->CreateChannel(chId);

ch->AddBackend(std::make_shared<Logme::ConsoleBackend>(ch));
ch->AddLink(::CH); // the default channel usually already has ConsoleBackend

LogmeI(ch, "duplicated message");
```

In this example:
- `ch` has its own `ConsoleBackend`
- `ch` is linked to the default channel `CH`
- `CH` also has a `ConsoleBackend`

As a result, the message is printed **twice**.

**How to fix**
- Avoid attaching the same backend to both a channel and its linked parent
- Or rely on routing via links without duplicating backends

---

## Why is there no output?

There are several common reasons why log messages may not appear.

### 1. Logging is compiled out in Release builds

By default, logging may be **disabled in Release builds** to eliminate runtime overhead.

If logging is required in Release builds, the application must be built with the
`LOGME_INRELEASE` macro enabled.

### 2. The channel does not exist

Declaring a channel ID alone is **not sufficient**.

```cpp
Logme::ID ch{"some_name"};
LogmeI(ch, "hello"); // message will be dropped
```

The channel must be explicitly created before it can be used.

### 3. The channel has no backends and no links

Even after creating a channel, messages will still be dropped if the channel:
- has no backends
- and is not linked to another channel that has backends

```cpp
auto ch = Logme::Instance->CreateChannel(ch);
LogmeI(ch, "hello2"); // still dropped
```

Add at least one backend:

```cpp
ch->AddBackend(std::make_shared<Logme::ConsoleBackend>(ch));
```

### 4. Message level is filtered out

Each channel has a log level filter.  
By default, `CreateChannel()` sets the level to `LEVEL_INFO`.

```cpp
LogmeD(ch, "hello3"); // dropped because LEVEL_DEBUG < LEVEL_INFO
```

Lower the channel log level if needed:

```cpp
ch->SetLevel(Logme::Level::LEVEL_DEBUG);
```

### 5. The channel is disabled

A disabled channel drops all messages unconditionally:

```cpp
ch->SetEnabled(false);
LogmeI(ch, "hello4"); // dropped
```

---

## Why does formatting not work?

Formatting issues are usually caused by **mixing incompatible formatting styles**.

Logme provides **two distinct macro families**, each using its own formatting mechanism.

### `LogmeI`, `LogmeE`, ... — `{}`-style formatting

These macros use C++20-style formatting (`std::format`-like syntax):

```cpp
LogmeI("value={}", 1); // correct
```

Using C-style format specifiers will not work:

```cpp
LogmeI("value=%i", 1); // prints: value=%i
```

### `fLogmeI`, `fLogmeE`, ... — C-style `%` formatting

These macros expect classic C-style formatting:

```cpp
fLogmeI("value=%i", 1); // correct
```

Using `{}` placeholders here will not work:

```cpp
fLogmeI("value={}", 1); // prints: value={}
```

### Formatting summary

| Macro family | Formatting style |
|-------------|------------------|
| `LogmeI`, `LogmeE`, ... | `{}` (C++20 / std::format style) |
| `fLogmeI`, `fLogmeE`, ... | `%` (C-style formatting) |

---

# Typical Configuration Mistakes

## Adding backends to multiple linked channels

Attaching the same type of backend (for example `ConsoleBackend`) to both a channel
and its linked parent channel often results in **duplicated output**.

**Recommendation**  
Attach backends at a single routing level and use channel links only for propagation.

---

## Creating channels but never configuring them

Creating a channel without configuring it explicitly often leads to
situations where messages are silently dropped.

```cpp
auto ch = Logme::Instance->CreateChannel("net");
// no backends, no links, default level
```

**Recommendation**
- Always add at least one backend
- Or link the channel to another channel that already has backends

---

## Relying on default log levels unintentionally

The default channel level is `LEVEL_INFO`.  
Debug messages will not be visible unless the level is lowered explicitly.

**Recommendation**
- Set channel levels explicitly in configuration code or JSON
- Avoid relying on implicit defaults

---

## Mixing formatting macro families

Using `{}` placeholders with `fLogme*` macros or `%` specifiers with `Logme*` macros
will always result in unformatted output.

**Recommendation**
- Use `Logme*` macros for modern C++20-style formatting
- Use `fLogme*` macros only when C-style formatting is required

---

## Assuming logging is enabled in Release builds

Release builds may completely remove logging code.

**Recommendation**
- Enable `LOGME_INRELEASE` if logging is required
- Document this requirement clearly in build instructions
