# Architecture

logme is built around a flexible, runtime-configurable logging architecture.

The system is composed of channels, backends, and routing rules that form
a directed graph. This graph can be created statically, loaded from JSON,
or modified at runtime.

---

## Core Concepts

- **Channels** define logical entry points for log messages
- **Backends** define where messages are written
- **Routing** defines how messages propagate
- **Subsystems** provide semantic grouping of messages
- **OutputFlags** control formatting and visibility

---

## Channels and Routing

Channels may be linked together, forming routing graphs.
Messages emitted to one channel may be delivered through multiple paths.

The channel that outputs a message may differ from the channel
specified by the user.

---

## Subsystems

Subsystems are orthogonal to channels.

They allow selective inclusion or exclusion of logical groups
of messages without modifying channel structure.

Subsystems are especially useful when:
- a single log file is used
- certain features generate verbose output

---

## Message Formatting

The final appearance of a log message is controlled by `OutputFlags`.

This includes:
- field selection
- formatting
- console behavior
- routing modifiers

Formatting decisions are made late in the pipeline,
allowing dynamic control.
