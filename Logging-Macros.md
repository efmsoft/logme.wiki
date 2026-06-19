# Logging Macros

The `logme` library provides a flexible set of logging macros for both classic
*printf-style* formatting and modern `std::format` syntax.

This page describes the C++ macro API. Pure C projects use the same public
entry header, but expose a smaller C macro layer. See [[C API|C-API]].

```cpp
// This call produces the following string: Example showing how to use it
fLogmeI("Example showing how to {}", "use it");
```

![Macro Scheme](logging_macro_scheme.png)

There are **two main macro families**:

- `LogmeX` — printf-style formatting (`%` specifiers)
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

If the macro is called **with a format string**, it immediately emits a log
message:

```cpp
LogmeI("value is %i", 23);
LogmeD("hello world");

fLogmeI("value is {}", 23);
fLogmeD("hello world");
```

If the macro is called **without a message format string** (while optional
Channel / Subsystem / Override parameters may still be provided), it returns a
stream object:

```cpp
LogmeI() << "value is " << 23;
LogmeD() << "hello world";
LogmeI(CH, Subsys, Ovr) << "value = " << v;
```

---

## Optional Parameters

Each logging macro may accept up to **three optional parameters before the
message**:

1. Channel (ID or smart pointer)
2. Subsystem ID
3. Override object

General form:

```text
LogmeX([channel], [subsystem], [override], message...)
fLogmeX([channel], [subsystem], [override], message...)
```

Any of the first three parameters may be omitted, but when present they must
appear in this order.

---

## Channels

A channel controls where the message is delivered.

You may specify:

- a channel ID
- a `ChannelPtr`

If a channel is explicitly provided, the message is sent directly to it.
If omitted, logme resolves:

1. thread-local channel override (if set)
2. the lexical `CH` identifier
3. otherwise the default channel

Using a `ChannelPtr` is slightly faster and also enables the early precheck path
that can skip evaluating later macro arguments when the channel is inactive.

---

## `g` suffix

Normally, when no explicit channel is provided, logme resolves the default
channel by the unqualified name `CH`.
This allows a class to provide its own member `CH`.

Use macros ending with `g` to force **global-scope** lookup (`::CH`), which is
useful in static methods.

---

## Subsystems

Subsystem IDs allow grouping messages independently of channel structure.
Subsystem reporting can then be changed at runtime without rewriting routing.

```cpp
LOGME_SUBSYSTEM(subA, "subA");
LogmeD(subA, "test");
```

---

## Overrides

Overrides allow temporary modification of output behavior for a single message.
They can also be used for one-time and rate-limited logging patterns.

```cpp
Logme::Override ovr;
ovr.Add.DisableLink = true;

LogmeI(ovr, "Establishing connection");
```

For scope helpers such as one-time/per-object/per-call-site suppression, see
[[Override Scopes|Override-Scopes]].

---

## Format Style

### `LogmeX` (printf-style)

```cpp
LogmeI("value is %i", 23);
```

### `fLogmeX` (`std::format`)

```cpp
fLogmeI("value is {}", 23);
```

The `fLogme...` family is available only when `std::format` support is enabled
in the build.

---



## Collapse macros

Collapse macros reduce repeated log noise at a specific call site while still writing the first occurrence.

```cpp
LogmeW_Collapse(3, "network error: connection refused");

LogmeE_CollapseIgnore(
  "request_id=[0-9]+"
  , 10
  , "request_id=%llu backend unavailable"
  , requestId
);
```

The exact-message forms are:

- `LogmeD_Collapse(limit, ...)`
- `LogmeI_Collapse(limit, ...)`
- `LogmeW_Collapse(limit, ...)`
- `LogmeE_Collapse(limit, ...)`
- `LogmeC_Collapse(limit, ...)`

The regex-normalized forms are:

- `LogmeD_CollapseIgnore(ignoreRegex, limit, ...)`
- `LogmeI_CollapseIgnore(ignoreRegex, limit, ...)`
- `LogmeW_CollapseIgnore(ignoreRegex, limit, ...)`
- `LogmeE_CollapseIgnore(ignoreRegex, limit, ...)`
- `LogmeC_CollapseIgnore(ignoreRegex, limit, ...)`

`LogmeX_Collapse` compares the final formatted message text at the macro call site. Other log records written between two attempts do not reset that call site. `LogmeX_CollapseIgnore` removes substrings matched by `ignoreRegex` before comparing, but still prints the original formatted message.

See [[Collapse Logging|Collapse]] for the full behavior and usage guidance.

---


## Check, PLOG, and count-based rate macros

logme provides critical check macros for code that wants assertion-like diagnostics while still using the normal `LogmeC` path:

```cpp
LogmeCheck(ptr != nullptr) << "missing object";
LogmeCheckEq(actual, expected) << "unexpected value";
LogmePCheck(fd >= 0) << "open failed";
```

`LogmeCheck...` macros write `LEVEL_CRITICAL` records when the check fails. Whether a critical record terminates the process is controlled by the fatal handler installed on the logger. By default, `LogmeC` and failed checks do not abort the process. See [Fatal Handling](Fatal-Handling).

`LogmeD_P`, `LogmeI_P`, `LogmeW_P`, `LogmeE_P`, and `LogmeC_P` append the current system error text to a stream-style record. `LogmePCheck` does the same for failed critical checks.

For count-based rate limiting, use `LogmeX_FirstN` and `LogmeX_EveryN`:

```cpp
LogmeW_FirstN(3) << "printed only for first three attempts";
LogmeI_EveryN(100) << "printed every 100th attempt";
```

These are count-based controls. They complement the existing time-based `_Every(ms)` macros and the collapse family.

Projects migrating from Google glog can include [glog Compatibility](Glog-Compatibility) for `LOG`, `CHECK`, `PLOG`, `DLOG`, `VLOG`, `LOG_FIRST_N`, and `LOG_EVERY_N`.

---

## Crash logging macros

Crash logging macros are intentionally separate from normal `LogmeX` logging. They bypass channels, backends, runtime control, output flags, rotation, retention, C++ streams, `std::format`, and the async queue. Use them only for emergency crash markers or carefully controlled crash-handler diagnostics.

Prepare a crash file before the crash:

```cpp
Logme::Instance->OpenCrashLog("crash.log");
Logme::Instance->SetCrashOutputMask(Logme::CRASH_OUTPUT_FILE | Logme::CRASH_OUTPUT_STDERR);
```

Formatted crash macros use C `printf`-style formatting into a fixed buffer:

```cpp
LogmeCrash("fatal error: code=%d", code);
LogmeCrashToFile("fatal error: code=%d", code);
LogmeCrashToStderr("fatal error: code=%d", code);
LogmeCrashToStdout("fatal error: code=%d", code);
LogmeCrashTo(Logme::CRASH_OUTPUT_FILE | Logme::CRASH_OUTPUT_STDERR,
             "signal received: %d", signum);
```

Raw crash macros write string literals without formatting:

```cpp
LogmeCrashRaw("SIGABRT received\n");
LogmeCrashRawToFile("SIGABRT received\n");
LogmeCrashRawToStderr("SIGABRT received\n");
LogmeCrashRawToStdout("SIGABRT received\n");
LogmeCrashRawTo(Logme::CRASH_OUTPUT_FILE | Logme::CRASH_OUTPUT_STDERR,
                "SIGABRT received\n");
```

Use `LogmeC`, checks, and fatal handlers for controlled fatal conditions in normal code. Use `LogmeCrashRaw` when the normal logging path is too risky to call from a crash or signal handler. See [Crash Logging](Crash-Logging).

---

## Trace point macros

Trace point macros use the same level naming style as normal logging macros, but their runtime behavior is different. They count hits at the call site while disabled and emit log records only after matching trace points are enabled through runtime control.

```cpp
LogmeTPt("ProcessItem entered: %s", ARGS1(value));
LogmeW_TPt("rare branch: %s", ARGS1(value));
fLogmeTPt("worker {} iteration {}", workerId, i);
```

Because trace points are controlled by location pattern and have counters, they are documented separately. See [Trace Points](Trace-Points).

---

## Summary

- `LogmeX` -> `%` formatting
- `fLogmeX` -> `{}` formatting (`std::format`)
- optional parameters: channel, subsystem, override
- empty call returns stream form
- `g` suffix avoids local/member `CH` lookup
- explicit `ChannelPtr` enables the strongest early runtime precheck
- collapse macros aggregate repeated attempts at the call site; see [Collapse Logging](Collapse)
- trace point macros are runtime-controlled diagnostics; see [Trace Points](Trace-Points)
- check and glog compatibility macros are documented in [Fatal Handling](Fatal-Handling) and [glog Compatibility](Glog-Compatibility)
- crash logging macros are documented in [Crash Logging](Crash-Logging)


---

⚠️ **CRITICAL: Do NOT use `LogmeX` macros without braces in `if/else` chains**

The following pattern is **forbidden** and will lead to incorrect behavior or compilation errors:

```cpp
if (something)
  LogmeI(message1);
else
  LogmeI(message2);
```

`LogmeX` macros expand to a control-flow construct similar to:

```cpp
if (condition)
  /* logging code */
```

After macro expansion, the `else` binds to the **inner** `if` (introduced by the macro), not the outer one. This is a classic dangling-else problem.

**Minimum safe pattern (brace the branch with the macro):**

```cpp
if (something)
{
  LogmeI(message1);
}
else
  LogmeI(message2);
```

**Important:** this cannot be fixed inside the macro, because `LogmeX` supports stream-style usage:

```cpp
LogmeI() << "value: " << x;
```

Wrapping the macro body in `{}` would break valid usage patterns.

`fLogmeX` macros (format-style) do not have this limitation in the same way.


---

See also: [Function tracing](Function-Tracing)
