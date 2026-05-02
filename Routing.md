# Routing

This page describes the routing and filtering order that is actually visible in
`Detail/Precheck.h`, `Detail/Dispatch.h`, `Logger.cpp`, and `Channel.cpp`.

Routing in logme is not just “send to channel, then to backends”. The pipeline
contains both logger-level and channel-level checks, and a few of them happen
*before* expensive argument preparation.

---

## High-Level Pipeline

For a typical macro call, processing can involve the following stages:

1. compile-time activation check
2. global condition callback
3. optional precheck of the explicit target channel
4. context construction
5. override-based suppression / rate limiting
6. subsystem filtering
7. initial channel selection
8. channel-level enabled / filter / link checks
9. backend delivery
10. optional error-channel delivery for `Error` / `Critical`

Any stage may drop the record.

---

## Stage 1: compile-time activation

If `_LOGME_ACTIVE` is false, the logging macros expand to an inert branch.
This is how logme avoids runtime overhead in builds where logging is compiled
out entirely.

This is separate from runtime muting. A compiled-out call does not even reach
`Logger::Condition()`.

---

## Stage 2: global condition callback

The macros call `Logger::Condition()` before dispatch.
By default this is `Logger::DefaultCondition()`, which always returns `true`.

`Logger::SetCondition()` can replace it with a global callback used to mute or
suppress logging before normal processing begins.

---

## Stage 3: precheck

The helper functions in `Detail/Precheck.h` perform a lightweight “would this
log at all?” check for a narrow set of cases:

- if the first optional argument is a `ChannelPtr`
- if a `Do` macro resolves its channel before the preparation expression runs

The precheck uses only:

- error-channel presence for `Error` / `Critical`
- channel pointer existence
- channel filter level
- channel active state

This matters because it can skip later argument evaluation. For example,
`LogmeI(ch, "%s", Expensive())` does not evaluate `Expensive()` when `ch` is an
inactive `ChannelPtr`.

The `Precheck` test suite covers this behavior.

---

## Stage 4: context construction

`Detail::Dispatch` builds a `Context` object using:

- the cached call-site record (`ContextCache`)
- the severity level
- the default `CH` / `SUBSID` pointers
- method, file, and line
- optional channel / subsystem / override parameters

The logger then resolves thread-local defaults and performs higher-level checks.

---

## Stage 5: override checks

Overrides are not only formatting modifiers. They can also suppress repeated
messages.

The exact policy is implemented by `Override` and the helper generators used by
examples such as `OneTime` and `OnceEvery`.

In practice this stage is where per-call-site, per-object, or per-invocation
flood protection can drop the record before delivery.

---

## Stage 6: subsystem filtering

If the record carries a subsystem ID, the logger checks the blocked and allowed
subsystem lists.

The logic is:

- blocked subsystems are dropped
- if the allowed list is not empty, only listed subsystems pass
- if the allowed list is empty, all non-blocked subsystems pass

This happens before normal channel delivery.

---

## Stage 7: initial channel selection

If the caller supplied an explicit channel, that target is used.
Otherwise the logger resolves:

1. thread-local channel override, if set
2. the lexical `CH` identifier
3. the default channel object

Logging to a plain `ID` is valid even if that channel does not currently exist,
but such a record produces no output unless the channel is created and routed.

---

## Stage 8: per-channel processing

`Channel::Display()` performs the following work for every channel in the route:

1. increment access counter
2. check `Enabled`
3. enter the thread-local `DisplayReentryGuard`
4. run optional display filter callback
5. compare message level with the channel filter level
6. merge per-message override flags with channel flags
7. propagate to the linked channel unless `DisableLink` is set
8. deliver to attached, non-frozen backends

A few details matter here:

- linked channels are visited before this channel’s own backends
- each channel formats independently with its own flags
- a display filter sees `context.GetText()` before final backend output

---

## Re-entry and cycle handling

Routing can be recursive: backends may log again, and channels may link to other
channels that eventually point back.

logme prevents same-thread re-entry on the same channel by using the
thread-local `DisplayReentryGuard`.

What this means in practice:

- a backend may forward a record to a *different* channel
- logging back into the *same* channel is suppressed
- link cycles are cut once a channel already exists in the current thread-local
  routing stack

The `ReentryGuard` tests cover both same-channel recursion and link cycles.

---

## Error channel dispatch

`WouldLog()` in the precheck immediately allows `Error` and `Critical` if an
error channel is configured.

At delivery time, such records may be forwarded to the error channel in
addition to their normal route. This does **not** bypass filtering inside the
error channel itself; that channel still applies its own enabled state, flags,
links, and backends.

See also: [[Error Channel|Error-Channel]].

---

## Key Properties

- filtering is staged; some checks happen before argument evaluation
- channel links do not imply flag inheritance
- one logical record may be rendered differently on each routed channel
- recursive delivery is guarded per thread, per channel
- error-channel forwarding is additive, not a filter bypass
