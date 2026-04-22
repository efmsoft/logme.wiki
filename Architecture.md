# Architecture

logme is built around a runtime-configurable logging graph, but the actual
execution model is more specific than “channel -> backend”. A message goes
through an early precheck, context construction, per-channel routing, and only
then reaches attached backends.

The same public API supports three usage styles:

- stream-style logging (`LogmeI() << ...`)
- printf-style logging (`LogmeI("value=%d", v)`)
- `std::format`-style logging (`fLogmeI("value={}", v)` when enabled)

This page describes the structure that is directly visible in the source code.

---

## Core Concepts

- **Logger** owns channels, the default channel, subsystem state, home-directory
  settings, the file-manager factory, and the optional control server.
- **Channels** are routing nodes. A channel has its own level filter, enabled
  flag, output flags, optional link target, optional display filter, and a list
  of attached backends.
- **Backends** are output sinks. Built-in backends include Console, Debug,
  File, SharedFile, Buffer, and RingBuffer.
- **Context** stores the metadata of a single log record: level, channel,
  subsystem, method, file, line, and optional per-message override.
- **Overrides** can modify formatting/routing for a single record and can also
  rate-limit or suppress repetitive messages.
- **Subsystems** are orthogonal to channels. They are checked early and do not
  change routing topology.

---

## Execution pipeline

At a high level the implementation follows this sequence:

1. **Compile-time activation check**  
   If `_LOGME_ACTIVE` is false, the macros compile to an inert branch and no
   logging work is performed.

2. **Global condition callback**  
   `Logger::Condition()` is checked first. By default it always returns `true`.

3. **Precheck for explicit channel arguments**  
   If the first optional macro argument is a `ChannelPtr`, or a `Do` macro is
   given a channel/ID, logme can reject the call before evaluating expensive
   user expressions. This is implemented in `Detail/Precheck.h`.

4. **Context construction**  
   `Detail::Dispatch` builds a `Context` object from the cached call-site data,
   severity, default channel identifiers, method, file, line, and the optional
   channel/subsystem/override parameters.

5. **Logger-level filtering**  
   The logger applies override checks, subsystem checks, thread-channel/thread-
   override resolution, and error-channel logic before handing the record to the
   initial channel.

6. **Per-channel processing**  
   Each channel performs enabled checks, display-filter execution, level
   filtering, linked-channel propagation, and backend delivery.

7. **Backend output**  
   Each backend formats the final line for its owner channel via
   `context.Apply(owner, owner->GetFlags(), ...)` and writes or stores it using
   its own policy.

---

## Early-cost model

Two details are important for understanding the “low overhead” claim:

- When logging is compiled out, the macro body is not executed at all.
- When an explicit `ChannelPtr` or `Do` channel argument is provided, logme can
  often skip evaluating later macro arguments if the target channel is already
  known to be inactive.

This optimization is intentionally narrow: if the first optional argument is not
an explicit channel-like object, the precheck falls back to normal evaluation.

The tests `Precheck` and `SingleEvaluation` cover these guarantees.

---

## Channels and routing

Channels form a directed routing graph through `AddLink()` / `link`.
A message may be processed by multiple channels, and each channel formats the
message with its own `OutputFlags`.

Important properties visible in `Channel::Display()`:

- linked channels are processed before the current channel’s backends
- the linked channel receives the already prepared context, but re-applies its
  own flags when formatting
- disabling links for one record is implemented through `Override::Add` /
  `Override::Remove` and the `DisableLink` bit

logme also protects against recursive re-entry on the same channel by using the
thread-local `DisplayReentryGuard`.

---

## Subsystems

Subsystems are checked before normal channel delivery.
The logger maintains a reported-subsystem list plus a mode flag
(`BlockReportedSubsystems`):

- when block mode is enabled, listed subsystems are suppressed
- when block mode is disabled, only listed subsystems are allowed through

This makes subsystems a semantic filter, not a routing primitive.

---

## Formatting

Formatting is driven by `OutputFlags` and happens per owner channel.
That means a single logical record may appear differently on different channels
if it is routed through links.

Built-in flags cover timestamp, signature, location, method, error prefix,
thread/process identifiers, channel name, console behavior, subsystem name, and
procedure-related fields.

---

## Runtime control and configuration

The JSON loader builds channel objects, backend configurations, subsystem state,
home-directory watchdog settings, and finally starts the optional control
server.

The control server can then inspect and modify parts of the live topology:
channel state, levels, output flags, subsystem policy, and attached backends.
It does **not** expose the full JSON configuration language.
