# How-To Guide

This page starts with a practical problem and points to the shortest reliable way to solve it with logme.

Use it when you know what you need to achieve but do not yet know which logme concept, macro, backend, or tool is responsible for it. The detailed reference pages remain authoritative for complete API and configuration descriptions.

---

## Start logging

### Add logme to an existing CMake project

Use the repository root with `add_subdirectory()` when logme is part of the source tree and link the static target `logme` or shared target `logmed`. Use `find_package(logme CONFIG REQUIRED)` for an installed package and link `logme::logme`. Enable only the build options the application actually needs.

See [CMake Integration](CMake-Integration).

### Write the first log message

No explicit initialization is required for the default setup:

```cpp
#include <Logme/Logme.h>

int main()
{
  LogmeI("application started");
  return 0;
}
```

The default channel writes to the console and, on Windows Debug builds, to the debugger output.

See [Getting Started](Getting-Started) and [Basic example](Examples-Basic).

### Load the logging setup from JSON

Build logme with JsonCpp support, then load the configuration and keep the returned error text:

```cpp
std::string error;
if (!Logme::Instance->LoadConfigurationFile(
      "logme.json"
      , std::string()
      , &error))
{
  LogmeE("cannot load logme configuration: %s", error.c_str());
  return 1;
}
```

Use JSON for production channel topology, output flags, file lifecycle policy, subsystem filters, and the control server.

See [Configuration](Configuration), [JSON Configuration](Configuration-JSON), and [Typical Usage examples](Examples-TypicalUsage).

### Configure production file logging

Use `FileBackend` with append mode, time rotation, size-based archive rotation, retention, compression, and optionally a directory watchdog. Do not implement rotation in application code.

Follow [How to configure production file logging](How-To-Production-File-Logging).

---

## Choose the right logging call

### Choose between printf, stream, and `std::format` style

Use:

- `LogmeI("value=%d", value)` for the lowest formatting overhead and familiar C-style formatting;
- `LogmeI() << "value=" << value` when stream syntax is materially clearer;
- `fLogmeI("value={}", value)` when `{}` formatting is preferred and enabled in the build.

See [Choosing Logging Macros](Choosing-Logging-Macros), [Logging Macros](Logging-Macros), and [Format API example](Examples-FormatApi).

Further reading: [C++ Logging Macros: Why Are They So Complex?](https://tips.efmsoft.com/cpp-logging-macros-why-so-complex/).

### Avoid evaluating expensive arguments when the record is filtered out

Pass an explicit `ChannelPtr` as the first macro argument when possible. This lets logme reject an inactive channel before evaluating later arguments.

For work that is itself expensive, use the `_Do` form so the work runs only after the log call passes precheck:

```cpp
LogmeD_Do(
  channel
  , std::string dump = BuildLargeDiagnosticDump()
  , "%s"
  , dump.c_str()
);
```

See [Choosing Logging Macros](Choosing-Logging-Macros), [Precheck example](Examples-Precheck), and [Message Filtering](Message-Filtering).

### Trace function entry, exit, duration, arguments, and result

Use the `LogmeP` macro family instead of writing matching entry/exit messages manually.

See [Function Tracing](Function-Tracing) and [Procedure example](Examples-Procedure).

Further reading: [Function Profiling with the logme Library](https://tips.efmsoft.com/function-profiling-with-the-logme-library/amp/).

### Dump a binary packet only when diagnostics are enabled

Keep buffer formatting behind the logging precheck. The `DumpBuffer` example shows the intended pattern.

See [DumpBuffer example](Examples-DumpBuffer) and [Choosing Logging Macros](Choosing-Logging-Macros).

---

## Make logs readable

### Separate components, requests, and output destinations

Use channels for routing and destination policy, subsystems for functional tags, and thread context when lower-level code should automatically use the current request or worker channel.

Follow [How to design a readable logging topology](How-To-Readable-Logging-Topology).

### Give worker threads readable names

Use `LogmeThreadName(channel, "worker-name")` in the worker scope and enable thread ids in the output flags. Keep `LogmeThreadChannel(...)` in the same scope when channel-less lower-level calls must follow that worker's destination.

See [Readable Logging Topology](How-To-Readable-Logging-Topology), [Multithread example](Examples-Multithread), and [OutputFlags](OutputFlags).

### Put HTTP, TLS, database, and cache messages in one file but filter them independently

Keep one channel and assign short subsystem identifiers such as `http`, `tls`, `db`, and `cache`. Change their allow/block state or level independently.

See [Subsystems](Subsystems) and [Subsystem Level Overrides](Subsystem-Level-Overrides).

### Create a separate log for one request, connection, or client

Create a temporary channel, attach or link it to the required destinations, and install it as the current thread channel while processing the request:

```cpp
auto requestChannel = Logme::Instance->CreateChannel();
requestChannel->AddLink(::CH);

{
  LogmeThreadChannel(requestChannel->GetID());
  LogmeI("request accepted");
  // Process the request and call lower-level code here.
}

Logme::Instance->Autodelete(requestChannel->GetID());
```

Channel-less logging in called code uses the request channel while the thread-context object is in scope. Temporary channels must then be deleted; `Autodelete()` safely removes the channel after its backends become idle.

See [ThreadContext example](Examples-ThreadContext) and [Channel Links](Channel-Hierarchy).

### Aggregate all errors into a separate file

Create a normal `errors` channel with a `FileBackend`, then call:

```cpp
Logme::Instance->SetErrorChannel("errors");
```

Error and critical records are still delivered to their original channel and are additionally copied to the error channel.

See [Error Channel](Error-Channel).

### Stop the same record from appearing twice

A common cause is a channel that has both a local backend and a link to another channel with an equivalent backend. Either keep only one delivery path or use `DisableLink` for the exceptional record.

See [Routing](Routing), [Channel Links](Channel-Hierarchy), and [Override Scopes](Override-Scopes).

---

## Control noise

### Write a message only once

Use `_Once` when only the first occurrence matters:

```cpp
LogmeW_Once("configuration file is missing; using defaults");
```

### Write at most once per interval

Use `_Every` when no repeat summary is needed:

```cpp
LogmeI_Every(1000, "worker is still waiting");
```

### Collapse thousands of repeated errors into summaries

Use `_Collapse` or `_CollapseEvery` when the first occurrence and a repeat count are useful. Use the `Ignore` variants when request ids, timestamps, counters, or addresses make each formatted line different.

```cpp
LogmeW_CollapseEvery(1000, "backend connection failed; retrying");
```

See [Collapse Logging](Collapse) and [Collapse example](Examples-Collapse).

Further reading: [Как не утонуть в одинаковых ошибках: CollapseXXX в logme](https://tips.efmsoft.com/ru/odinakovye-oshibki-v-logah-collapse-logme/).

---

## Enable diagnostics without restarting

### Turn on debug logging for one channel

Connect with `logmectl`, enable the channel, and lower its threshold:

```bash
logmectl -p 7791 channel --enable http
logmectl -p 7791 level --channel http debug
```

Follow [How to run live diagnostics](How-To-Live-Diagnostics).

### Turn on debug logging for one subsystem only

Keep routing unchanged and replace the level for one subsystem:

```bash
logmectl -p 7791 subsystem --set-level DSL DEBUG
```

Remove the override after the investigation:

```bash
logmectl -p 7791 subsystem --remove-level DSL
```

See [Subsystem Level Overrides](Subsystem-Level-Overrides).

### Enable one dormant diagnostic point

Add a trace point to the source and activate only that call site during an incident:

```bash
logmectl -p 7791 trace enable '*WorkerLoop*'
```

See [Trace Points](Trace-Points) and [Trace Points example](Examples-TracePoints).

### Apply temporary diagnostic settings at process startup

Call `ApplyEnvironmentControl()` from the application and start the process with:

```bash
LOGME_CONTROL="channel --enable http; level --channel http debug" ./app
```

Use `ControlPolicy::Safe()` unless the environment is fully trusted.

See [Environment Control](Environment-Control) and [Control Policies](Control-Policies).

### Use a browser instead of the command line

Run `logmeweb` to inspect channels, subsystems, trace points, logs, and manual commands through the same control interface used by `logmectl`.

See [logmeweb](Logmeweb).

---

## Investigate logging overhead

### Find the exact logging statements responsible for CPU or I/O load

Start the built-in profiler, reproduce a representative workload, stop collection, and inspect both byte-heavy and frequency-heavy call sites:

```bash
logmectl -p 7791 logstat start
# reproduce the workload
logmectl -p 7791 logstat stop
logmectl -p 7791 logstat outputs --backend FileBackend --sort bytes --limit 50
logmectl -p 7791 logstat outputs --backend FileBackend --sort records --limit 50
```

Follow [How to investigate logging performance](How-To-Investigate-Logging-Performance).

### Determine whether FileBackend is keeping up

Inspect asynchronous file-worker statistics:

```bash
logmectl -p 7791 logstat files --sort written-bytes --limit 20
logmectl -p 7791 logstat files --sort dropped-bytes --limit 20
logmectl -p 7791 logstat files --sort errors --limit 20
```

Non-zero queue drops or write errors require investigation; simply hiding messages does not fix a storage failure.

See [Log Source Profiling](Log-Source-Profiling) and [File Backend](Backend-File).

### Keep the last N messages without permanently writing verbose logs

Attach `RingBufferBackend` to the diagnostic channel:

```bash
logmectl -p 7791 backend --channel net --add ring --max-items 200
```

Use `Join()` from application code when the recent history needs to be included in an error report.

See [Recent-History Capture](Recent-History-Capture) and [Ring Buffer Backend](Backend-RingBuffer).

---

## Handle startup failures, fatal conditions, and crashes

### Preserve diagnostics before the final configuration is loaded

Use the default logger or a small temporary channel/backend immediately, load the authoritative configuration, and report configuration errors through the already available early path.

Follow [How to handle startup, fatal, and crash diagnostics](How-To-Startup-Fatal-Crash-Diagnostics).

### Flush asynchronous logs before controlled termination

Install a fatal handler when a critical record must terminate the process:

```cpp
Logme::Instance->SetFatalHandler([]()
{
  std::abort();
});
```

logme calls `FlushAll()` before the handler. Do not use this normal pipeline from a signal handler.

See [Fatal Handling](Fatal-Handling).

### Write a minimal marker from a crash or signal handler

Open the crash file while the process is healthy, then use the separate emergency path:

```cpp
Logme::Instance->OpenCrashLog("crash.log");
```

```cpp
LogmeCrashRawToFile("SIGABRT received\n");
```

See [Crash Logging](Crash-Logging).

---

## Troubleshoot unexpected output

### A logging call produces no visible record

Check the problem in this order: compile-time activation, actual channel, channel level, subsystem filters, configuration loading, routing, and backend health. Do not enable every channel and level at once.

Follow [How to troubleshoot missing, duplicate, or lost records](How-To-Troubleshoot-Logging).

### The same record appears twice

Inspect channel links, local backends, the error channel, and physical file destinations. A source channel with a local backend plus a link to another equivalent backend is a common cause.

Use `DisableLink` only for an exceptional record; fix the graph when duplication is systematic.

See [Routing](Routing), [Error Channel](Error-Channel), and [Override Scopes](Override-Scopes).

### Records disappear during bursts or shutdown

Inspect FileBackend queue-drop/write-error counters and the ConsoleBackend overflow policy. Confirm that the orderly shutdown path drains normal backends.

```bash
logmectl -p 7791 logstat files --sort dropped-bytes --limit 20
logmectl -p 7791 logstat files --sort errors --limit 20
```

Follow [How to troubleshoot missing, duplicate, or lost records](How-To-Troubleshoot-Logging).

---

## Integrate with application and platform code

### Use logme from a pure C translation unit

Use `<Logme/LogmeC.h>` and the explicit `_Ch`, `_Sid`, and `_Ovr` macro families. The C API also exposes channel creation, basic backends, configuration loading, flush, and shutdown.

See [C API](C-API), [C API example](Examples-CApi), and [Application and Platform Integration](How-To-Integrate-and-Extend).

### Send accepted records to a GUI, test collector, or telemetry bridge

Attach `CallbackBackend` and install the callback from code. Keep the callback fast and copy formatted bytes before returning when they must survive the call.

See [Callback Backend](Backend-Callback) and [Application and Platform Integration](How-To-Integrate-and-Extend).

### Keep diagnostics in memory

Use `BufferBackend` for one bounded byte buffer and `RingBufferBackend` for the latest N complete records.

See [Buffer Backend](Backend-Buffer), [Recent-History Capture](Recent-History-Capture), and [Application and Platform Integration](How-To-Integrate-and-Extend).

### Let several processes append to one file

Use `SharedFileBackend` only when shared open/append/close behavior is required. Prefer `FileBackend` for a log owned by one process.

See [SharedFileBackend](Backend-SharedFile) and [Application and Platform Integration](How-To-Integrate-and-Extend).

### Write service records to Windows Event Log

Use `WindowsEventLogBackend`, configure the event source/id/category, and flush before an orderly exit when required.

See [Windows Event Log Backend](Backend-WindowsEventLog), [WindowsEventLogBackend example](Examples-WindowsEventLogBackend), and [Application and Platform Integration](How-To-Integrate-and-Extend).

### Implement a destination that logme does not provide

Derive from `Logme::Backend`, implement `Display(Context&)`, and define real lifecycle semantics before claiming async support.

See [Custom Backends](Custom-Backends) and [Application and Platform Integration](How-To-Integrate-and-Extend).

---

## Produce or protect machine-readable logs

### Produce JSON or XML without changing logging calls

Change the channel `OutputFlags` or select a JSON/XML flags preset in configuration. Each runtime record remains an independent JSON object or XML event.

See [Structured Logging](Structured-Logging), [Structured Output example](Examples-StructuredOutput), and [Structured and Protected Logs](How-To-Structured-and-Protected-Logs).

### Convert an existing text log into a finalized JSON or XML document

Use `logmefmt` when conversion should happen after collection:

```bash
logmefmt --input text --output json --in app.log --out app.json --finalize
```

See [logmefmt](Logmefmt) and [Structured and Protected Logs](How-To-Structured-and-Protected-Logs).

### Make file logs unreadable during normal operation

Provide an obfuscation key to logme and let `FileBackend` write binary obfuscated records. Use `logmeobf` later to deobfuscate a selected file.

This is protection against casual inspection, not compliance-grade encryption or access control.

See [Log Obfuscation](Log-Encryption), [logmeobf](Logmeobf), and [Structured and Protected Logs](How-To-Structured-and-Protected-Logs).

### Hide selected format strings from plain-text binary inspection

Use `OBF(...)` for selected string literals:

```cpp
LogmeI(OBF("authentication failed for user=%s"), user.c_str());
```

This is compile-time literal obfuscation. It is separate from file-record obfuscation and does not make sensitive values safe to log.

See [Structured and Protected Logs](How-To-Structured-and-Protected-Logs).

---

## Migration

### Keep glog-style `LOG`, `CHECK`, `PLOG`, and `VLOG` while migrating

Enable the compatibility header first, then gradually move important areas to channels, subsystems, and runtime control.

Follow [How to migrate an existing logging system](How-To-Migrate-to-Logme) and see [glog Compatibility](Glog-Compatibility).

Further reading: [Migrating from glog to logme](https://tips.efmsoft.com/from-glog-to-logme/).

### Move from spdlog loggers and sinks

Map a spdlog logger to a logme channel and its sinks to channel backends. Review routing explicitly because logme links are not logger inheritance.

Follow [How to migrate an existing logging system](How-To-Migrate-to-Logme).

Further reading: [Migrating from spdlog to logme](https://tips.efmsoft.com/migrate-from-spdlog-to-logme/) and [Logging channels in C++: spdlog vs logme](https://tips.efmsoft.com/channels-in-c-logging-libraries-spdlog-vs-logme/).

---

## Detailed runbooks

- [Configure production file logging](How-To-Production-File-Logging)
- [Design a readable logging topology](How-To-Readable-Logging-Topology)
- [Run live diagnostics without restarting](How-To-Live-Diagnostics)
- [Investigate logging performance](How-To-Investigate-Logging-Performance)
- [Handle startup, fatal, and crash diagnostics](How-To-Startup-Fatal-Crash-Diagnostics)
- [Troubleshoot missing, duplicate, or lost records](How-To-Troubleshoot-Logging)
- [Integrate with application and platform code](How-To-Integrate-and-Extend)
- [Produce structured and protected logs](How-To-Structured-and-Protected-Logs)
- [Migrate an existing logging system](How-To-Migrate-to-Logme)
