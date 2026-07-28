# Subsystems

Subsystems provide a lightweight way to tag log messages by functional area.
They are independent of channels and backends.

A channel answers the question **where should this message go?**
A subsystem answers the question **what part of the program produced this message?**

Typical subsystem names are short tags such as `net`, `http`, `tls`, `db`,
`cache`, `auth`, `sync`, or `defrag`.

---

## Concept

A subsystem is stored in a `Logme::SID` value and can be attached to a log
message. If `OutputFlags::Subsystem` is enabled, the subsystem is printed in
log output as a `#name` field.

Subsystem filtering is performed before a message reaches the target channel or
backend. This means a filtered subsystem does not write to files, console,
debugger output, ring buffers, or any other backend.

Subsystems are useful when one log stream contains many functional areas and you
want to suppress or focus on one area without changing channel topology.

---

## SID names are limited to eight characters

`Logme::SID` is intentionally compact. A text subsystem name is packed into a
64-bit integer, so only the first eight bytes are stored.

```cpp
LOGME_SUBSYSTEM(SUBSID, "http");     // good
LOGME_SUBSYSTEM(SUBSID, "defrag");   // good
LOGME_SUBSYSTEM(SUBSID, "database-cache"); // truncated to "database"
```

Use short stable tags. Prefer `db`, `cache`, `auth`, `tls`, `http`, `sync`, or
`defrag` over long descriptive names.

When a runtime string longer than eight characters is passed to `SID::Build()`,
logme emits a warning to the internal `CHINT` channel and still uses the
truncated value. This makes accidental collisions easier to notice.

---

## Declaring a subsystem

The usual way is to declare a subsystem identifier with `LOGME_SUBSYSTEM`.

```cpp
LOGME_SUBSYSTEM(NetSid, "net");
```

You can then pass it explicitly to logging calls that accept a subsystem id:

```cpp
LogmeI(NetSid, "connected");
```

The more common style is to declare the identifier with the special name
`SUBSID`. Logging macros automatically use `SUBSID` from the current scope.

```cpp
LOGME_SUBSYSTEM(SUBSID, "net");

void Connect()
{
  LogmeI("connected");        // carries the "net" subsystem
}
```

This works especially well for a source file, class, or module where all log
messages belong to the same logical area.

---

## Class-level subsystem

A class can define `SUBSID` once and all normal logging calls inside the class
can use it automatically.

```cpp
class HttpClient
{
  LOGME_SUBSYSTEM(SUBSID, "http");

public:
  void Send()
  {
    LogmeI("sending request");
  }
};
```

For static methods, use the `g` macro variants that look for global/class
`CH` and `SUBSID`:

```cpp
LogmeIg("static method message");
```

---

## Filtering model

logme uses two subsystem filter lists:

- **blocked subsystems** — messages with these subsystem ids are dropped;
- **allowed subsystems** — when this list is not empty, only these subsystem ids
  are logged.

The order is important:

1. If a subsystem is in the blocked list, the message is dropped.
2. If the allowed list is not empty, only subsystem ids from that list are logged.
3. If the allowed list is empty, all non-blocked subsystem messages are logged.
4. Messages without a subsystem are not affected by subsystem filtering.

This gives a natural default configuration: with both lists empty, subsystem
filtering does not remove anything.

It also gives a useful focused-debugging mode: add one or more subsystems to the
allowed list to keep only those areas, and optionally add a noisy subsystem to
the blocked list to suppress it even if it is otherwise allowed.

---

## Programmatic API

Use the explicit blocked/allowed API for new code:

```cpp
Logme::Instance->AddBlockedSubsystem(Logme::SID::Build("http"));
Logme::Instance->RemoveBlockedSubsystem(Logme::SID::Build("http"));

Logme::Instance->AddAllowedSubsystem(Logme::SID::Build("tls"));
Logme::Instance->RemoveAllowedSubsystem(Logme::SID::Build("tls"));

Logme::Instance->ClearBlockedSubsystems();
Logme::Instance->ClearAllowedSubsystems();
Logme::Instance->ClearSubsystemFilters();
```

Old functions such as `ReportSubsystem()`, `UnreportSubsystem()`, and
`SetBlockReportedSubsystems()` are kept for source compatibility, but they are
obsolete. New code should not use the old "reported subsystem" terminology.

---

## Per-subsystem level overrides

A named subsystem can replace the level of every channel that receives its records.
This allows one functional area to become more verbose or less verbose without creating a separate channel.

```cpp
Logme::Instance->SetSubsystemLevel(
  Logme::SID::Build("DSL"),
  Logme::LEVEL_DEBUG
);
```

The override is global for the logger and replaces the channel level for matching records.
It does not bypass blocked/allowed subsystem filtering.

See [Subsystem Level Overrides](Subsystem-Level-Overrides) for selection priority, C++ API, JSON configuration, runtime commands, and examples.

---

## Dynamic control command

The control server exposes subsystem filtering through the `subsystem` command.

Show current filters:

```text
subsystem
```

Block or unblock a subsystem:

```text
subsystem --block http
subsystem --unblock http
```

Allow or disallow a subsystem:

```text
subsystem --allow tls
subsystem --disallow tls
```

Clear filters:

```text
subsystem --clear-blocked
subsystem --clear-allowed
subsystem --clear
```

Check one subsystem:

```text
subsystem --check http
```

---

## Configuration

New configuration should use explicit `blocked` and `allowed` arrays:

```json
{
  "subsystems": {
    "blocked": ["noise"],
    "allowed": ["http", "tls"]
  }
}
```

If `allowed` is empty or absent, all non-blocked subsystem messages are logged.
If `allowed` contains values, only listed subsystem messages are logged unless
they are also blocked.

The old configuration shape with `block-listed` and `list` is still accepted for
compatibility:

```json
{
  "subsystems": {
    "block-listed": true,
    "list": ["http"]
  }
}
```

When `block-listed` is `true`, `list` is interpreted as blocked subsystems. When
it is `false`, `list` is interpreted as allowed subsystems.

---

## When to use channels and when to use subsystems

Use channels when you need different destinations, formats, backends, levels, or
files.

Use subsystems when messages still belong to the same destination but you want to
selectively include or exclude a logical area.

A good rule of thumb:

```text
channel   = output route
subsystem = functional tag
```

For example, `main` can be the channel writing to `app.log`, while `http`, `tls`,
`db`, and `cache` are subsystems inside that same file.
