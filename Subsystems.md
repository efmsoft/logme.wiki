# Subsystems

Subsystems provide a logical grouping mechanism for log messages,
independent of channels and backends.

They allow fine-grained control over which messages are included
in logs without restructuring channel topology.

---

## Concept

A subsystem is a logical tag associated with a log message.

It represents a functional area or feature of the application,
such as:
- networking
- storage
- defragmentation
- cache
- database

Subsystems are orthogonal to channels.

---

## Why Subsystems Exist

Channels are well suited for:
- routing messages
- selecting backends
- splitting output into different files

Subsystems solve a different problem:
- selective inclusion or exclusion of message groups
- filtering within a single log stream

This is especially useful when:
- a single large log file is used
- some functional areas are only occasionally relevant

---

## Usage

Subsystem identifiers are specified as part of logging macros.

They are included in the output as the `#subsystem` field
when `OutputFlags.Subsystem` is enabled.

Subsystems can be enabled or disabled selectively,
allowing dynamic control over log verbosity.

---

## Subsystems vs Channels

| Aspect        | Channels                 | Subsystems               |
|---------------|--------------------------|--------------------------|
| Purpose       | Routing and output       | Logical grouping         |
| Affects files | Yes                      | No                       |
| Granularity   | Structural               | Semantic                 |
| Typical use   | Separate logs            | Filter within one log    |

Both mechanisms can be combined.

---

## Typical Example

An application writes all logs to a single file,
but uses a separate subsystem for storage defragmentation.

When defragmentation details are not needed,
the subsystem can be disabled without affecting other logs.
