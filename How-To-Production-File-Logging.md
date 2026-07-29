# How to Configure Production File Logging

This runbook builds a production-oriented `FileBackend` configuration with bounded disk usage and predictable file lifecycle behavior.

The recommended model is:

```text
application calls -> channel -> asynchronous FileBackend -> active file
                                                     -> completed archives
                                                     -> compression
                                                     -> retention cleanup
```

Use JSON for this setup. Programmatic construction is useful for small fixed applications, but JSON exposes the complete lifecycle policy without recompiling the application.

---

## 1. Build with JSON support

`LoadConfiguration()` and `LoadConfigurationFile()` require logme to be built with JsonCpp support. See [CMake Integration](CMake-Integration) for the current option and dependency model.

---

## 2. Load configuration and keep the error text

```cpp
#include <string>

#include <Logme/Logme.h>

static bool ConfigureLogging()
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

The loader is strict about wrong JSON types. Always keep the textual error instead of replacing it with a generic "configuration failed" message.

---

## 3. Use a complete production configuration

```json
{
  "home-directory": {
    "path": "logs",
    "watch-dog": {
      "enable": true,
      "max-size": "2Gb",
      "check-periodicity": "30s",
      "file-extension": [".log", ".gz"]
    }
  },
  "flags": {
    "production-text": {
      "timestamp": "local",
      "signature": true,
      "method": true,
      "threadid": true,
      "channel": true,
      "subsystem": true,
      "location": "short",
      "format": "text",
      "eol": true
    }
  },
  "channels": [
    {
      "name": "",
      "flags": "production-text",
      "level": "info",
      "backends": [
        {
          "type": "ConsoleBackend",
          "async": true
        },
        {
          "type": "FileBackend",
          "file": "application.log",
          "append": true,
          "rotation": "daily",
          "max-size": "128Mb",
          "on-size-limit": "rotate",
          "archive": "archive/application.{date}.{index}.log",
          "compression": "gz",
          "retention": {
            "max-files": 30,
            "max-age": "30d",
            "max-total-size": "1Gb",
            "clean-on-start": true
          }
        }
      ]
    }
  ]
}
```

This configuration does four different jobs:

- `rotation: "daily"` completes the active file when the time period changes;
- `max-size` plus `on-size-limit: "rotate"` completes an oversized active file instead of truncating it;
- `retention` bounds the archives produced by this backend;
- `home-directory.watch-dog` bounds total matching disk usage across the logging directory.

These mechanisms complement each other. They are not aliases.

---

## 4. Choose the active file name

`file` names the active file. Relative paths are resolved against `home-directory.path`.

Keep the active file name stable when operators, service scripts, or support tools expect one predictable path:

```json
"file": "application.log"
```

Use archive placeholders for completed files rather than changing the active path every time period.

---

## 5. Choose rotation policy

Supported time rotation values are `hourly`, `daily`, `weekly`, `monthly`, and disabled variants documented in [JSON Configuration](Configuration-JSON).

Use:

- hourly for very high-volume services or operationally independent hourly bundles;
- daily for most long-running services;
- weekly or monthly only when volume is low and support workflows prefer larger files.

Time rotation does not itself bound a file that grows unexpectedly inside one period. Combine it with `max-size` for that case.

---

## 6. Rotate instead of truncate on size limit

```json
"max-size": "128Mb",
"on-size-limit": "rotate",
"archive": "archive/application.{date}.{index}.log"
```

The archive pattern is required for size-based rotation and must contain `{index}` so several files completed in the same period remain distinct.

Use `truncate` only when preserving older content is not important. For production diagnostics, rotation is normally safer because it retains the completed file for later analysis.

---

## 7. Add retention

```json
"retention": {
  "max-files": 30,
  "max-age": "30d",
  "max-total-size": "1Gb",
  "clean-on-start": true
}
```

Retention applies to completed archives matching this backend's archive pattern.

A file is eligible for removal when the configured limits require cleanup. Active files owned by registered `FileBackend` instances are protected from the directory watchdog.

`max-parts` remains available as a legacy alias for `retention.max-files`, but new configuration should use the explicit `retention` object.

---

## 8. Add compression only for completed archives

```json
"compression": "gz"
```

Compression runs after a file is completed. The active log remains directly writable and readable.

Gzip compression has an effect only when the current build resolved `USE_ZLIB` to enabled. Without zlib support the configuration value is accepted, but completed archives are not compressed.

Compression is useful when archive volume is significant, but it also adds background work. Do not use it as a substitute for reducing accidental high-frequency logging.

---

## 9. Add the directory watchdog as a final disk bound

Per-backend retention knows only about archives produced by one backend pattern. The directory watchdog controls total matching files in the logger home directory.

Use both when several file backends share one logging directory:

```json
"watch-dog": {
  "enable": true,
  "max-size": "2Gb",
  "check-periodicity": "30s",
  "file-extension": [".log", ".gz"]
}
```

Do not rely only on the watchdog when each backend has its own retention requirement. A global size limit cannot express "keep 30 HTTP archives and 10 audit archives."

---

## 10. Decide whether one or several file channels are needed

Keep one file channel when messages share:

- the same file;
- the same retention policy;
- the same output format;
- the same operational ownership.

Create separate channels when audit, security, request, or performance logs need independent files or lifecycle rules.

Use subsystems, not extra channels, when messages remain in the same destination and only need functional filtering.

See [How to design a readable logging topology](How-To-Readable-Logging-Topology).

---

## 11. Verify the result under load

Use the built-in profiler to inspect the destination and file worker:

```bash
logmectl -p 7791 logstat start
# run representative traffic
logmectl -p 7791 logstat stop
logmectl -p 7791 logstat outputs --backend FileBackend --sort bytes --limit 30
logmectl -p 7791 logstat files --sort written-bytes --limit 20
logmectl -p 7791 logstat files --sort dropped-bytes --limit 20
logmectl -p 7791 logstat files --sort errors --limit 20
```

Expected healthy signals:

- accepted bytes eventually approach written bytes after flushing;
- queue-dropped records and bytes remain zero;
- write errors remain zero;
- batch sizes are not dominated by accidental high-frequency one-line records.

See [How to investigate logging performance](How-To-Investigate-Logging-Performance).

---

## Common mistakes

### Adding a file backend through runtime control and expecting full production policy

Runtime control can add a backend by type, but detailed file path, rotation, archive, and retention policy belong in JSON configuration.

### Giving the channel both a file backend and a link to another equivalent file channel

This creates duplicate output. Review [Routing](Routing) before combining local backends and links.

### Using only `max-size` with truncation

This bounds the active file but discards older context. Use size-based archive rotation when history matters.

### Using only archive retention without a global directory bound

Several backends, crash files, manually copied files, or legacy names can still consume the directory. Use the watchdog when total disk usage must be bounded.

### Treating obfuscation as encryption

File obfuscation protects against casual inspection. It is not access control or compliance-grade encryption. See [Log Obfuscation](Log-Encryption).

---

## Reference

- [File Backend](Backend-File)
- [File Rotation & Retention](File-Rotation)
- [JSON Configuration](Configuration-JSON)
- [Threading Model](Threading-Model)
- [Log Source Profiling](Log-Source-Profiling)

## Further reading

- [Async Logging Is Not a Silver Bullet — What Actually Limits Performance](https://tips.efmsoft.com/async-logging-is-not-a-silver-bullet/)
- [What Does LOG_INFO() Really Cost? A Benchmark of C++ Logging Libraries](https://tips.efmsoft.com/cpp-logging-performance-benchmark/)
