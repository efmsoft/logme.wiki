# How to Migrate an Existing Logging System to logme

A safe migration should preserve existing diagnostics first and introduce logme-specific routing and runtime control in later steps.

Do not combine library replacement, message rewriting, severity redesign, file-layout redesign, and performance tuning in one change.

---

## 1. Inventory the current contract

Before changing code, record:

- macro or method families in use;
- severity semantics;
- fatal/check termination behavior;
- logger/channel names;
- sink destinations and file policies;
- async queue behavior;
- formatting patterns;
- rotation and retention policy;
- runtime configuration mechanisms;
- tests that depend on exact output.

This identifies behavior that must be preserved temporarily and behavior that can be deliberately changed.

---

## 2. Introduce logme without changing all call sites

Integrate and build logme first. Enable Release logging only when the current system logs in Release.

For an in-tree or submodule integration:

```cmake
add_subdirectory(external/logme)

target_link_libraries(app PRIVATE logme)
target_compile_features(app PRIVATE cxx_std_20)
target_compile_definitions(app PRIVATE LOGME_INRELEASE)
```

For the current Linux static package built with zlib support, create the exported public dependency targets before loading `logmeConfig.cmake`:

```cmake
find_package(ZLIB REQUIRED)
find_package(Threads REQUIRED)
find_package(logme CONFIG REQUIRED)

target_link_libraries(app PRIVATE logme::logme)
target_compile_features(app PRIVATE cxx_std_20)
target_compile_definitions(app PRIVATE LOGME_INRELEASE)
```

The current package config does not create `ZLIB::ZLIB` or `Threads::Threads` before importing the target. Omit `ZLIB` for a package built without zlib; `Threads` applies to the non-Windows static export. These calls are not needed for root `add_subdirectory()`, where the logme build creates the required targets.

Create a minimal console/file configuration that matches the old destination closely enough for comparison.

See [CMake Integration](CMake-Integration) and [Getting Started](Getting-Started).

---

## 3. Migrate from glog with the compatibility header

Replace the glog include with:

```cpp
#include <Logme/GlogCompat.h>
```

The compatibility layer provides:

```cpp
LOG(INFO) << "server started";
PLOG(ERROR) << "open failed";
CHECK(ptr != nullptr) << "missing object";
VLOG(2) << "verbose detail";
LOG_FIRST_N(WARNING, 3) << "first failures";
LOG_EVERY_N(INFO, 100) << "periodic progress";
```

Important semantic difference: `LOG(FATAL)` and failed `CHECK` produce critical records, but termination occurs only when the application installs a fatal handler.

```cpp
#include <cstdlib>

Logme::Instance->SetFatalHandler([]()
{
  std::abort();
});
```

The compatibility layer does not implement glog `RAW_LOG` or `--vmodule`.

See [glog Compatibility](Glog-Compatibility) and [Fatal Handling](Fatal-Handling).

Further reading: [Migrating from glog to logme](https://tips.efmsoft.com/from-glog-to-logme/).

---

## 4. Replace numeric VLOG intent with named diagnostics

Keep `VLOG` during the first mechanical migration. Then classify the actual purpose:

- use a subsystem when many call sites belong to one functional area;
- use a trace point for dormant diagnostics at one source location;
- use a separate channel when destination/routing policy differs;
- use `_Do` when expensive diagnostic work must be gated.

Named diagnostics are easier to control during a production incident than a project-wide numeric verbosity level.

See [Subsystems](Subsystems), [Trace Points](Trace-Points), and [Choosing Logging Macros](Choosing-Logging-Macros).

---

## 5. Map spdlog loggers and sinks deliberately

A useful initial mapping is:

| spdlog concept | logme concept |
|---|---|
| logger | channel |
| sink | backend |
| logger level | channel level |
| pattern | `OutputFlags` |
| async logger/thread pool | backend-specific async path |
| default logger | default channel |

Do not map spdlog logger relationships to logme links automatically. A logme link routes an accepted record into another channel; it is not configuration inheritance.

Typical first-stage replacement:

```cpp
Logme::ID id{"network"};
auto network = Logme::Instance->CreateChannel(id);

LogmeI(network, "connection accepted: peer=%s", peer.c_str());
```

Attach console/file backends through JSON or code, then add links only where aggregate delivery is intentional.

Further reading:

- [Migrating from spdlog to logme](https://tips.efmsoft.com/migrate-from-spdlog-to-logme/)
- [Logging channels in C++: spdlog vs logme](https://tips.efmsoft.com/channels-in-c-logging-libraries-spdlog-vs-logme/)

---

## 6. Move destination policy into configuration

After call sites write through logme, move stable topology into JSON:

- channel names and levels;
- links;
- output flags;
- file paths;
- rotation, archives, retention, and compression;
- subsystem filters;
- control-server endpoint settings.

This separates application code from deployment-specific logging policy. Control access policy itself remains an application decision configured through `SetControlServerPolicy()`.

See [JSON Configuration](Configuration-JSON) and [Production File Logging](How-To-Production-File-Logging).

---

## 7. Replace global categories with channels and subsystems

Use channels only when routing or destination policy differs. Use subsystems for functional classification inside the same destination graph.

Example:

```cpp
void ReportHandshake(const Logme::ChannelPtr& connection)
{
  LOGME_SUBSYSTEM(SUBSID, "tls");
  LogmeI(connection, "TLS handshake completed");
}
```

This avoids creating one physical file or logger object for every category.

See [Readable Logging Topology](How-To-Readable-Logging-Topology).

---

## 8. Preserve third-party and lower-level logging context

When a lower-level library uses channel-less logme calls, install the current channel around the call chain:

```cpp
{
  LogmeThreadChannel(connectionChannel->GetID());
  CallTlsLibrary();
}
```

This avoids threading a channel parameter through every intermediate function while keeping request or connection logs together.

See [Thread Context example](Examples-ThreadContext).

---

## 9. Revisit repetition controls

Map existing rate limits by intent:

| Existing behavior | logme mechanism |
|---|---|
| first N occurrences | `_FirstN` |
| every Nth occurrence | `_EveryN` |
| at most once per time interval | `_Every` |
| first occurrence plus repeat summary | `_Collapse` / `_CollapseEvery` |
| variable fields prevent text equality | `_CollapseIgnore` |

Do not mechanically replace every old `LOG_EVERY_N` with one mechanism. Count-based and time-based controls answer different operational questions.

See [Collapse Logging](Collapse) and [Choosing Logging Macros](Choosing-Logging-Macros).

---

## 10. Validate behavior before optimizing

Run both functional and workload checks:

- expected records appear at each severity;
- fatal/check behavior matches project policy;
- no duplicate link/backend path exists;
- rotation and retention behave as intended;
- shutdown drains async output;
- structured fields remain parseable where consumers depend on them;
- logging overhead is measured under idle and representative load.

Use the built-in profiler only after functional behavior is correct:

```bash
logmectl -p 7791 logstat start
# run representative workload
logmectl -p 7791 logstat stop
logmectl -p 7791 logstat outputs --sort bytes --limit 30
logmectl -p 7791 logstat outputs --sort records --limit 30
```

See [Logging Performance Investigation](How-To-Investigate-Logging-Performance).

---

## 11. Remove compatibility code gradually

A practical sequence is:

1. compile and route existing calls through logme;
2. establish equivalent files and severity behavior;
3. add a controlled fatal policy;
4. convert high-value areas to explicit channels/subsystems;
5. replace numeric verbose controls with named diagnostics;
6. introduce runtime control and trace points;
7. replace costly or noisy call sites with precheck/collapse patterns;
8. remove the compatibility include when no old macros remain.

Each step should be independently testable and reversible.

---

## Reference

- [CMake Integration](CMake-Integration)
- [glog Compatibility](Glog-Compatibility)
- [Core Concepts](Core-Concepts)
- [Choosing Logging Macros](Choosing-Logging-Macros)
- [Readable Logging Topology](How-To-Readable-Logging-Topology)
- [Runtime Control](Runtime-Control)
- [Log Source Profiling](Log-Source-Profiling)
