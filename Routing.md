# Routing

Routing in logme is implemented by cooperation between precheck helpers, `Logger::DoLog()`, and `Channel::Display()`. It is not only “send to channel, then write to backends”. Some decisions happen before expensive arguments are evaluated, some happen before the target channel is chosen, and some happen inside the channel while it is holding its data lock.

This page follows the current code in `Detail/Precheck.h`, `Logger.cpp`, and `Channel.cpp`.

## Early precheck

The earliest useful routing decision is made by `Detail::WouldLogFirst()`. It can only make a cheap decision when the first optional argument is something it understands, most importantly a `ChannelPtr`. In that case `WouldLog()` checks:

- error-channel presence for `Error` / `Critical`
- channel pointer validity
- channel level filter
- channel active state

That last point is important. `Channel::GetActive()` is true when the channel is linked or when it is enabled and has at least one backend. If an explicit `ChannelPtr` is inactive, a call such as a printf-style log can be rejected before later arguments are evaluated.

The precheck is deliberately conservative. If the first optional argument is not a supported channel-like object, the helper returns true and normal dispatch continues. That avoids breaking valid call forms just to optimize a case that cannot be proven cheaply.

## Logger-level routing

After a `Context` is constructed, `Logger::DoLog()` applies policy that is global to the logger.

First it handles repetition limits stored in `Override`. If an override has `MaxRepetitions` set and the counter already reached the limit, the record is dropped before channel delivery.

Then it applies subsystem filtering. A blocked subsystem is rejected immediately. If the allowed subsystem list is not empty, a subsystem must appear in that list. This happens before normal channel delivery and before the error-channel copy.

The logger then resolves the initial channel. If the context already has a direct channel pointer, that pointer is used. Otherwise the logger looks up the channel by id. Thread-local channel selection may also have been applied earlier when the context was prepared for the call.

If the initial channel does not exist, the record is dropped.

## Channel active check and error-level exception

Before formatting, `Logger::DoLog()` calls `ch->IsOutputActive(context)`. That check combines the channel's level filter and active state.

For non-error records, an inactive or filtered channel ends processing. For `Error` and `Critical`, the code checks whether an error channel is configured. This is why precheck also treats error levels specially: even if the original channel is not active, the configured error channel may still need to receive the record.

This is not a promise that error records bypass all filters. Subsystem filtering has already happened. The special behavior is about channel activity and error-channel duplication, not about ignoring the logger's semantic filters.

## Inside `Channel::Display()`

Once a record reaches `Channel::Display()`, the channel does the rest of the routing work.

The sequence in current code is:

1. return immediately during shutdown
2. increment `AccessCount`
3. lock channel data
4. drop the record if the channel is disabled
5. enter `DisplayReentryGuard`
6. run `DisplayFilter`, if installed
7. check the channel level filter
8. apply channel flags and per-record override bits
9. route to the linked channel when a link exists and `DisableLink` is not set
10. send the record to each non-frozen backend

The display filter is called without holding the channel lock. The code copies the callback, unlocks, calls it, and then locks again if the record is accepted. This prevents user filter code from running under the channel's internal lock.

## Link behavior

A channel may link to another channel by id or by pointer. The id form stores a `SafeID` and resolves the destination through the logger when a record is displayed. The pointer form stores the target directly.

Linked delivery happens before delivery to the current channel's own backends. The code also unlocks the current channel before resolving or calling the linked channel; the source comment explicitly says that `Owner->GetChannel()` and `ch->Display()` must be called without the lock.

The linked channel is not just another backend. It can have different flags, a different level filter, its own display filter, and its own backends. A linked channel therefore receives the same logical context, not merely a byte string already finalized by the source channel.

`DisableLink` suppresses link traversal for one record. The error-channel copy uses this deliberately: `Logger::DoLog()` creates a temporary override, adds `DisableLink`, and calls the error channel so the duplicated error record does not continue through the error channel's link.

## Backend fan-out

After the optional link is processed, `Channel::Display()` iterates over `Backends`. A backend whose `Freezed` flag is true is skipped.

Backends decide how much work to do at this point. `FileBackend::Display()` checks whether the file is open and whether shutdown is requested, registers itself with the async file manager if needed, handles daily rotation, applies the context using the owner channel's flags, and appends the resulting bytes into its queue. `ConsoleBackend` has its own path for sync/async console output. `DebugBackend` writes to the debugger on Windows and does not behave like a normal console.

This split is intentional: channel routing remains generic, while buffering, flushing, color, redirection, and platform behavior stay inside backend implementations.

## Error channel routing

The error channel is handled in `Logger::DoLog()` after the original channel display. If the record level is `LEVEL_ERROR` or higher and an error channel name is configured, the logger looks up that channel. If the original channel name is different, it displays the same context on the error channel with `DisableLink` added.

That means the error channel is a second delivery path. It does not replace the original route and it is not the same as linking every channel to an errors channel. It is also not recursive: if the original channel is already the error channel, no duplicate is produced.

## Practical consequences

A few practical rules fall out of the implementation.

Use explicit `ChannelPtr` arguments when avoiding expensive argument evaluation matters. That is the case the precheck can prove cheaply.

Use links when you want channel-level processing on the forwarded record. Use multiple backends on one channel when you only want the same channel policy to write to several destinations.

Use `DisableLink` when a record must stay local to the current channel. This is especially useful for diagnostic or error aggregation paths where accidental loops would be confusing.

Use the error channel when the desired behavior is “copy all error and critical records to this dedicated channel after normal processing”. Do not model it as a normal fallback backend.
