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
- **Levels** define message severity and filtering
- **OutputFlags** control formatting and visibility

---

## Channels and Routing

Channels may be linked together, forming routing graphs.
Messages emitted to one channel may be delivered through multiple paths.

The channel that outputs a message may differ from the channel
specified by the user.

---

## Levels and Filtering

Each log message has an associated **severity level**:

- **Debug**
- **Info**
- **Warn**
- **Error**
- **Critical**

Each channel is configured with a **minimum level**.

Messages with a level **lower than the channel level** are **filtered out**
and do not enter the routing pipeline.

For example:
- A channel configured with level **Info** will accept `Info`, `Warn`, `Error`, and `Critical` messages
- `Debug` messages will be discarded at the channel entry point

Level filtering happens **early**, before routing, backend selection,
and formatting, making it an efficient mechanism for controlling log volume.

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
