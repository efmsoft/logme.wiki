# C API

logme provides a native C API for pure C translation units and mixed C/C++ projects.
The public entry point is the same as for C++:

```c
#include <Logme/Logme.h>
```

When this header is included from C code, logme exposes the C API and C logging macros.
The C layer is intentionally smaller than the C++ API, but it supports the normal production path: channels, basic backends, levels, printf-style messages, subsystem tags, per-message overrides, configuration loading, and shutdown.

## Minimal example

```c
#include <Logme/Logme.h>

int main(void)
{
  LogmeCreateChannel(
    "app"
    , LEVEL_DEBUG
  );

  LogmeAddConsoleBackend("app", 0);

  LogmeI("hello from C");
  LogmeW_Ch("app", "warning from channel");
  LogmeE_Sid("CORE", "error from subsystem");

  LogmeShutdown();
  return 0;
}
```

The repository also contains a dedicated `examples/CApi` example. Example wiki pages are generated from the corresponding `examples/<name>/README.md` files by `tools/sync_examples.py`.

## Logging levels

The C API uses the same level enum values as the C++ API:

```c
LEVEL_DEBUG
LEVEL_INFO
LEVEL_WARN
LEVEL_ERROR
LEVEL_CRITICAL
```

## Basic logging macros

The C macros use printf-style formatting:

```c
LogmeD("debug value: %d", value);
LogmeI("information message");
LogmeW("warning message");
LogmeE("error message");
LogmeC("critical message");
```

Unlike the C++ macros, the C macros do not provide stream-style output.
They always write a formatted message.

## Channels and subsystems

C does not have the same overload mechanism as C++, so channel and subsystem variants use explicit macro names:

```c
LogmeI_Ch("network", "message for channel");
LogmeI_Sid("HTTP", "message for subsystem");
LogmeI_ChSid("network", "HTTP", "message for channel and subsystem");
```

Conditional variants are also available:

```c
LogmeI_If(condition, "message only when condition is true");
```

## Channel API

### Create or delete a channel

```c
int LogmeCreateChannel(
  const char* channel
  , LogmeLevel level
);

void LogmeDeleteChannel(const char* channel);
```

### Change channel state

```c
void LogmeSetChannelLevel(
  const char* channel
  , LogmeLevel level
);

void LogmeSetChannelEnabled(
  const char* channel
  , int enabled
);
```

### Change channel flags

```c
void LogmeSetChannelFlags(
  const char* channel
  , LogmeOutputFlags flags
);
```

`LogmeOutputFlags` is the C-visible form of the same `OutputFlags` bit-field set used by the C++ API.

## Backend API

### Console backend

```c
int LogmeAddConsoleBackend(
  const char* channel
  , int async
);
```

### Debug backend

```c
int LogmeAddDebugBackend(const char* channel);
```

### File backend

```c
int LogmeAddFileBackend(
  const char* channel
  , const char* fileName
  , int append
  , size_t maxSize
  , int dailyRotation
  , int maxParts
);
```

### Backend cleanup and flushing

```c
void LogmeRemoveChannelBackends(const char* channel);
void LogmeFlushChannel(const char* channel);
void LogmeFlushAll(void);
```

## Direct write API

The macros are the normal way to write log messages from C, but the lower-level functions are also exposed:

```c
void LogmeWrite(
  LogmeLevel level
  , const char* channel
  , const char* subsystem
  , const char* function
  , const char* file
  , int line
  , const char* format
  , ...
);

void LogmeWriteV(
  LogmeLevel level
  , const char* channel
  , const char* subsystem
  , const char* function
  , const char* file
  , int line
  , const char* format
  , va_list args
);
```

## Source-site attribution

Standard C logging macros create a static `LogmeCContextCache` for each macro expansion. When on-demand [Log Source Profiling](Log-Source-Profiling) is active, this allows C call sites to be separated by source file, function, and line in the same way as C++ macro sites.

Normal application code does not need to manage this cache explicitly. The standard macro families use the site-aware functions automatically.

Direct calls to the legacy `LogmeWrite*` functions remain ABI-compatible, but calls that do not provide a site cache are grouped under the common C API context. Code that directly invokes the write API and needs exact attribution can use:

```c
LogmeWriteSite(...);
LogmeWriteSiteV(...);
LogmeWriteSiteOverride(...);
LogmeWriteSiteOverrideV(...);
```

The cache type and initializer are:

```c
LogmeCContextCache cache = LOGME_C_CONTEXT_CACHE_INIT;
```

The cache must have static or otherwise sufficiently long lifetime when the direct site-aware API is used repeatedly. Prefer the standard logging macros unless direct control is required.

## Overrides from C

The C API exposes a C-compatible override structure:

```c
typedef struct LogmeCOverride
{
  LogmeOutputFlags Add;
  LogmeOutputFlags Remove;
  int MaxRepetitions;
  int Repetitions;
  uint64_t MaxFrequency;
  uint64_t LastTime;
  const LogmeCShortenerPair* Shortener;
} LogmeCOverride;
```

Initialize it before use:

```c
LogmeCOverride once;
LogmeInitOverride(
  &once
  , 1
  , 0
);

LogmeI_Ovr(&once, "this message is printed once");
LogmeI_Ovr(&once, "this message is suppressed");
```

For rate-limited logging, keep the same `LogmeCOverride` object alive between calls because the repetition and timing state is stored inside it:

```c
static LogmeCOverride everySecond;
static int initialized = 0;

if (!initialized)
{
  LogmeInitOverride(
    &everySecond
    , -1
    , 1000
  );
  initialized = 1;
}

LogmeI_Ovr(&everySecond, "printed at most once per second");
```

Override macro variants follow the same naming style:

```c
LogmeI_Ovr(&overrideData, "message");
LogmeI_ChOvr("app", &overrideData, "message");
LogmeI_SidOvr("CORE", &overrideData, "message");
LogmeI_ChSidOvr("app", "CORE", &overrideData, "message");
```

## Configuration and shutdown

C code can load the same configuration files as C++ code:

```c
char error[512];

if (!LogmeLoadConfigurationFile(
  "logme.json"
  , NULL
  , error
  , sizeof(error)
))
{
  LogmeE("configuration error: %s", error);
}
```

The raw configuration text variant is also available:

```c
int LogmeLoadConfiguration(
  const char* configData
  , const char* section
  , char* errorBuffer
  , size_t errorBufferSize
);
```

`LogmeFlushAll()` can be used when the application wants to force pending log data to backends without destroying the logger configuration. This is useful before application-level crash or signal handling calls `abort()` or terminates the process.

Call `LogmeShutdown()` when the application wants to flush and stop logging explicitly:

```c
LogmeShutdown();
```

## Limitations compared with C++

The C API intentionally does not expose the full C++ surface.
The following features remain C++-only:

- stream-style logging with `operator <<`
- `fLogme...` macros based on `std::format`
- C++ overload-based macro dispatch
- C++ RAII helpers
- direct construction of C++ backend objects

Use the explicit C macro families (`_Ch`, `_Sid`, `_Ovr`) and the C wrapper functions instead.
