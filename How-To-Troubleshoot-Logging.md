# How to Troubleshoot Missing, Duplicate, or Lost Log Records

Use this runbook when logging calls exist but the observed output is incomplete, duplicated, unexpectedly large, or written to the wrong destination.

Troubleshoot in this order:

1. verify that the call site is compiled in;
2. verify channel, level, and subsystem filtering;
3. verify routing and backend attachment;
4. verify backend queue and write health;
5. verify flush and shutdown behavior.

Changing several controls at once usually hides the real cause.

---

## 1. Confirm that logging is compiled in

By default, logging macros are active in Debug builds. Release builds need `LOGME_INRELEASE` unless the project deliberately wants logging compiled out.

For CMake integration, check the compile definitions applied to the application target, not only to the logme library target.

```cmake
add_executable(app main.cpp)
target_link_libraries(app PRIVATE logme)
target_compile_definitions(app PRIVATE LOGME_INRELEASE)
```

A call that was compiled out cannot be restored through runtime control.

See [CMake Integration](CMake-Integration) and [Choosing Logging Macros](Choosing-Logging-Macros).

---

## 2. Check the actual channel

A call without an explicit channel normally uses the current thread channel and otherwise the default channel. A call with an explicit `ChannelPtr` or channel id does not use the thread fallback.

Inspect the runtime state:

```bash
logmectl -p 7791 list
logmectl -p 7791 channel
logmectl -p 7791 channel network
```

Check that the expected channel:

- exists;
- is enabled;
- has the expected level;
- owns a backend or links to a channel that owns one.

When lower-level code should follow the current request channel, keep `LogmeThreadChannel(...)` alive for the whole call chain.

See [Thread Context example](Examples-ThreadContext), [Channels](Core-Concepts), and [Routing](Routing).

---

## 3. Check the level threshold

A channel threshold suppresses records below that level. Inspect and change it explicitly:

```bash
logmectl -p 7791 level --channel network
logmectl -p 7791 level --channel network debug
```

Do not confuse a `Debug` severity with debug-build-only code. `LogmeD` can be present in a Release build when `LOGME_INRELEASE` is enabled, but it is still filtered by the channel level.

---

## 4. Check subsystem filters and overrides

A record may pass the channel level and still be rejected by subsystem filtering.

```bash
logmectl -p 7791 subsystem
logmectl -p 7791 subsystem --check TLS
```

Remember:

- the blocked list has priority;
- a non-empty allowed list becomes an allow-list;
- subsystem level overrides can replace the normal channel threshold for one subsystem.

Inspect or remove an unexpected override:

```bash
logmectl -p 7791 subsystem --check TLS
logmectl -p 7791 subsystem --remove-level TLS
```

See [Subsystems](Subsystems), [Subsystem Level Overrides](Subsystem-Level-Overrides), and [Message Filtering](Message-Filtering).

---

## 5. Verify configuration loading

Always keep the error string returned by the loader:

```cpp
std::string error;
if (!Logme::Instance->LoadConfigurationFile(
      "logme.json"
      , std::string()
      , &error))
{
  LogmeE("cannot load logme configuration: %s", error.c_str());
  return false;
}
```

If loading fails, do not assume that part of the requested graph was applied. Report the error through a logging path that already existed before the load attempt.

Also check `platform`, `build`, and channel `build` selectors. A syntactically correct backend can be intentionally excluded from the current platform or build type.

See [Configuration](Configuration) and [JSON Configuration](Configuration-JSON).

---

## 6. Find duplicate delivery paths

One accepted record can legitimately reach several destinations. Common duplicate causes are:

- a local backend plus a link to another channel with an equivalent backend;
- two backends writing to the same physical file;
- an error channel that intentionally receives an additional copy of `Error` and `Critical` records;
- repeated application calls that look identical but originate at different call sites.

Inspect the channel and link graph:

```bash
logmectl -p 7791 list
logmectl -p 7791 channel request
logmectl -p 7791 channel main
```

For one exceptional record that must stay in the source channel, disable link propagation with an override rather than changing the whole graph:

```cpp
Logme::Override localOnly;
localOnly.Add.DisableLink = true;
LogmeI(requestChannel, localOnly, "request-local diagnostic");
```

See [Channel Links](Channel-Hierarchy), [Routing](Routing), [Error Channel](Error-Channel), and [Override Scopes](Override-Scopes).

---

## 7. Distinguish duplicate routing from repeated call sites

If the same text is produced by a loop, reconnect path, polling thread, or retry handler, routing changes will not solve it.

Use the call-site profiler:

```bash
logmectl -p 7791 logstat start
# reproduce the problem
logmectl -p 7791 logstat stop
logmectl -p 7791 logstat top --sort records --limit 30
```

Then choose the correct source-level control:

- `_Once` for a one-time notice;
- `_Every` for a maximum time frequency;
- `_Collapse` when the repeat count matters;
- `_CollapseIgnore` when volatile fields make the formatted text different.

See [Collapse Logging](Collapse) and [How to investigate logging performance](How-To-Investigate-Logging-Performance).

---

## 8. Check FileBackend delivery health

A logging call can be accepted while the asynchronous file worker later encounters queue pressure or a write error.

```bash
logmectl -p 7791 logstat files --sort dropped-bytes --limit 20
logmectl -p 7791 logstat files --sort errors --limit 20
logmectl -p 7791 logstat files --sort written-bytes --limit 20
```

Interpret the result:

- non-zero dropped records or bytes means the queue overflow policy lost data;
- non-zero write errors means storage or file access failed;
- accepted bytes remaining far ahead of written bytes after the workload ends indicates a backlog;
- normal written counters with a missing file usually points to a path/template misunderstanding rather than a queue failure.

See [File Backend](Backend-File) and [Log Source Profiling](Log-Source-Profiling).

---

## 9. Check ConsoleBackend overflow policy

An asynchronous console can also lose records when configured with a dropping policy:

```json
{
  "type": "ConsoleBackend",
  "async": true,
  "queue-record-limit": 10000,
  "queue-byte-limit": "16Mb",
  "overflow-policy": "drop-oldest"
}
```

Available policies are `block`, `drop-new`, and `drop-oldest`.

Use `block` when preserving console records is more important than producer latency. Use a dropping policy only when the application explicitly accepts incomplete console output.

See [Console Backend](Backend-Console).

---

## 10. Flush and shut down deliberately

For an orderly exit, let normal logger shutdown drain asynchronous backends. When the application needs an explicit synchronization point, call:

```cpp
Logme::Instance->FlushAll();
```

Do not use `FlushAll()` from a POSIX signal handler or a badly damaged crash context. Use the prepared crash output path there.

If the process is terminated externally or exits with `_Exit`, `TerminateProcess`, or an equivalent immediate path, queued normal records may not be drained.

See [Fatal Handling](Fatal-Handling), [Crash Logging](Crash-Logging), and [How to handle startup, fatal, and crash diagnostics](How-To-Startup-Fatal-Crash-Diagnostics).

---

## 11. Do not use SharedFileBackend as a faster FileBackend

`SharedFileBackend` opens, appends, and closes the file for each record. It is intended for several processes sharing one file or for cases where the file must not stay open.

It has a simpler `max-size` truncation policy and does not provide the FileBackend queue, archive rotation, retention, compression, or detailed file-worker counters.

Unexpected truncation in a shared file may therefore be the configured behavior rather than a FileBackend rotation bug.

See [SharedFileBackend](Backend-SharedFile).

---

## 12. Minimal incident checklist

Collect these items before changing configuration:

```text
build type and LOGME_INRELEASE state
source call and its explicit/implicit channel
channel enabled state and level
subsystem blocked/allowed state and level override
channel link and backend list
configuration-loader error text
logstat top by records and bytes
logstat files dropped/error counters
shutdown or termination path
```

This usually separates filtering, routing, repetition, and backend delivery failures without guesswork.

---

## Reference

- [CMake Integration](CMake-Integration)
- [Message Filtering](Message-Filtering)
- [Routing](Routing)
- [Control Server](Control-Server)
- [File Backend](Backend-File)
- [Console Backend](Backend-Console)
- [Log Source Profiling](Log-Source-Profiling)
- [FAQ](FAQ)
