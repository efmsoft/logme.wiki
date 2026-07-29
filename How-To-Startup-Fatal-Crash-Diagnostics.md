# How to Handle Startup, Fatal, and Crash Diagnostics

Startup failures, controlled fatal conditions, and crash handlers require three different logging paths.

```text
early startup failure  -> normal logger with a minimal available destination
controlled fatal       -> normal logging pipeline + FlushAll() + fatal policy
signal/crash handler   -> separate prepared crash output
```

Do not use the most powerful path in the most damaged process state.

---

## 1. Start logging before loading the final configuration

logme can write through its default channel without explicit initialization:

```cpp
LogmeI("application startup begins");
```

This gives configuration loading, path resolution, certificate checks, and subsystem initialization a place to report failures before the production graph exists.

For applications that do not want the default console layout, create a small explicit startup channel and backend in code. Keep it simple and independent of resources that are not initialized yet.

---

## 2. Load the authoritative configuration and preserve the reason on failure

```cpp
static bool LoadLoggingConfiguration()
{
  std::string error;
  if (Logme::Instance->LoadConfigurationFile(
        "logme.json"
        , std::string()
        , &error))
  {
    return true;
  }

  LogmeE("cannot load logme configuration: %s", error.c_str());
  return false;
}
```

The error must be written through a path that already works before the failed configuration is applied.

Do not make the configuration error depend on the configuration that just failed to load.

---

## 3. Keep startup logging intentionally small

Useful startup records include:

- selected configuration path;
- configuration parse/apply failure;
- resolved log directory;
- inability to create a required file or directory;
- certificate/key availability result;
- initialization step name and failure reason;
- transition to the final logging configuration.

Avoid verbose success logging for every trivial initialization step. Startup logs should explain why the service could not reach its normal running state.

---

## 4. Use the error channel for normal runtime aggregation, not as crash output

A configured error channel is useful after the normal logger is operational:

```cpp
Logme::Instance->SetErrorChannel("errors");
```

It duplicates `Error` and `Critical` records to a normal channel and normal backends. It still uses the regular logging pipeline and is not safe as a crash-handler mechanism.

See [Error Channel](Error-Channel).

---

## 5. Define controlled fatal policy explicitly

`LogmeC` records `LEVEL_CRITICAL`. It does not terminate by default.

Install a fatal handler when the application policy requires termination:

```cpp
#include <cstdlib>

Logme::Instance->SetFatalHandler([]()
{
  std::abort();
});
```

When a fatal handler is installed, logme writes the critical record, calls `FlushAll()`, and then invokes the handler.

This is the correct path for detected invariants and controlled fatal conditions while normal application code, allocation, locks, channels, and backends remain usable.

---

## 6. Flush before orderly shutdown when required

```cpp
Logme::Instance->FlushAll();
```

Use this during orderly shutdown or before a controlled termination path when pending asynchronous records must be drained.

Do not call it from a POSIX signal handler or a context that may have interrupted logger or allocator internals. `FlushAll()` walks normal channels and backends.

---

## 7. Prepare crash output while the process is healthy

Open the emergency file during normal startup:

```cpp
Logme::Instance->OpenCrashLog("crash.log");
```

Optionally select more than one target:

```cpp
Logme::Instance->SetCrashOutputMask(
  Logme::CRASH_OUTPUT_FILE | Logme::CRASH_OUTPUT_STDERR
);
```

The crash path will not create directories, build a logging graph, attach backends, rotate files, or open the file later inside the handler.

---

## 8. Keep the crash handler minimal

For the strictest path, write a literal:

```cpp
static void HandleSigabrt(int)
{
  LogmeCrashRawToStderr("SIGABRT received\n");
  LogmeCrashRawToFile("SIGABRT received\n");

  ::signal(SIGABRT, SIG_DFL);
  ::abort();
}
```

When simple C formatting remains acceptable:

```cpp
static void HandleSignal(int signum)
{
  LogmeCrashToStderr("signal received: %d", signum);
  LogmeCrashToFile("signal received: %d", signum);

  ::signal(signum, SIG_DFL);
  ::abort();
}
```

The crash path bypasses channels, backends, C++ streams, `std::format`, rotation, retention, and asynchronous queues.

---

## 9. Choose the correct path

| Situation | Use |
|---|---|
| Configuration file cannot be loaded | normal early logging path |
| Required startup component fails cleanly | normal early logging path, then return failure |
| Invariant failure detected in normal code | `LogmeC`, `CHECK`, or equivalent controlled fatal path |
| Orderly shutdown with pending async output | `FlushAll()` |
| POSIX signal or crash handler | `LogmeCrashRaw` or `LogmeCrash` |
| Need both regular error history and emergency marker | error channel during normal operation plus prepared crash output |

---

## 10. Add recent history when the last normal events matter

A `RingBufferBackend` can keep the last N normal records in memory. This is useful before a controlled error report, but reading and joining the buffer still belongs to normal application context.

Do not attempt to traverse a ring buffer or normal backend graph from a badly damaged signal handler.

See [Recent-History Capture](Recent-History-Capture).

---

## Common mistakes

### Calling normal logging macros from a signal handler

The process may have interrupted the logger while holding a lock or using the allocator. Use the crash path instead.

### Opening the crash file inside the crash handler

Open it during healthy startup with `OpenCrashLog()`.

### Assuming `LogmeC` terminates automatically

Critical severity and termination policy are separate. Install a fatal handler explicitly.

### Calling `FlushAll()` from the crash handler

`FlushAll()` is a normal logging operation and is not signal-handler safe.

### Losing the configuration parser error

Always propagate or log the `std::string` error returned by the configuration loader.

### Building early logging on a subsystem that is not initialized yet

The startup path must depend on fewer resources than the component whose failure it reports.

---

## Reference

- [Getting Started](Getting-Started)
- [Configuration](Configuration)
- [Error Channel](Error-Channel)
- [Fatal Handling](Fatal-Handling)
- [Crash Logging](Crash-Logging)
- [Recent-History Capture](Recent-History-Capture)

## Further reading

- [Boot logging during early application initialization](https://tips.efmsoft.com/boot-logging-during-early-initialization/)
