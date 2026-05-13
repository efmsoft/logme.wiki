# Why logme is fast

logme is fast because it is designed to avoid unnecessary work before it starts. The library does not rely on one isolated optimization. Instead, the macro layer, channel model, filtering path, call-site cache, formatting choices, and backend architecture all work together.

The benchmark numbers are maintained in the separate [logbench](https://github.com/efmsoft/logbench) repository. The article with charts and methodology is available here: [docs/article.md](https://github.com/efmsoft/logbench/blob/main/docs/article.md).

## The most important case: logs that are present but inactive

In production code, many diagnostic points are intentionally left in place. Most of the time they are disabled, filtered out, or not routed anywhere. A logging library should make this case cheap.

logme treats this as a first-class scenario. A logging call can be rejected before message formatting and before output backend work. This is why the `null` benchmark is important: it measures the cost of having logging calls in hot code when no message should actually be emitted.

## Compile-time removal

When `_LOGME_ACTIVE` disables logging at compile time, the macro path becomes inert. This is the strongest mode because no runtime logging work remains at the call site.

## Early runtime filtering

When logging remains compiled in, logme still tries to reject messages as early as possible. Channels, levels, subsystem settings, and precheck helpers are used before the library prepares the final message whenever the call form allows it.

This matters because the most expensive log message is often not the final write. It is the work done before the message is known to be needed: argument construction, formatting, metadata preparation, and routing decisions.

## Per-call-site ContextCache

logme macros use a static `ContextCache` at the call site. The same logging statement usually executes many times, so static information should not be rebuilt from scratch every time.

The cache helps reuse information related to the call location and formatting context. This is one of the reasons repeated logging calls can stay cheap even when they are executed in tight loops.

## Separate APIs for separate costs

logme exposes several logging styles instead of pretending that all formatting methods cost the same:

- C-style macros for the fastest active-output path
- C++ stream-style macros for incremental message construction
- `fLogme...` macros for `{}` formatting when format support is enabled

The benchmark reports these modes separately. This makes the trade-off visible: stream-style logging is very convenient and still cheap when inactive, but actual stream message construction has a different active-output cost from C-style formatting.

## Asynchronous file backend

The file backend is designed for long-running applications. It batches output and uses a shared file-manager thread instead of forcing each producer thread to perform physical I/O for each line.

This is important for throughput, but it is also important for latency: application threads should spend as little time as possible inside the logging call.

## Console coordination

Console output is usually limited by the terminal and the operating system, not by formatting alone. logme coordinates console output so that synchronous and asynchronous console paths can preserve ordering. This is why console benchmark numbers are naturally much closer across libraries than null or file-only numbers.

## Runtime control is also a performance feature

Runtime control is often described as a diagnostic feature, but it is also part of the performance story. Because channels, subsystems, links, and backends can be controlled dynamically, detailed logging can stay dormant until it is actually needed.

This is different from always writing verbose logs and filtering them later. logme allows the application to avoid producing the noise in the first place.

## Related reading

The design philosophy is explained in more detail in the logging articles:

- [Logging articles, Russian](https://tips.efmsoft.com/ru/logging-ru/)
- [Logging articles, English](https://tips.efmsoft.com/logging/)

See also:

- [Performance](Performance)
- [Runtime Control](Runtime-Control)
- [Message Filtering](Message-Filtering)
- [Function Tracing](Function-Tracing)
