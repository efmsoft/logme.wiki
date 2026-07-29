# Building and Integrating logme (CMake)

This page describes how to integrate **logme** into your project using CMake,
including build variants, available compile-time definitions, and common
integration patterns.

logme can be built as:
- a **static library**
- a **shared (dynamic) library**

and integrated using:
- `add_subdirectory`
- `FetchContent`
- `find_package` via a provided CMake module

The native C API is built together with the library and does not require a
separate component. C projects include the dedicated public C header:

```c
#include <Logme/LogmeC.h>
```

---

## Top-level CMake options

The repository root `CMakeLists.txt` exposes these options:

```cmake
-DLOGME_BUILD_EXAMPLES=ON|OFF
-DLOGME_BUILD_TESTS=ON|OFF
-DLOGME_BUILD_STATIC=ON|OFF
-DLOGME_BUILD_DYNAMIC=ON|OFF
-DLOGME_BUILD_TOOLS=ON|OFF
-DLOGME_ENABLE_INSTALL=ON|OFF
-DUSE_JSONCPP=AUTO|ON|OFF
-DUSE_ZLIB=AUTO|ON|OFF
-DLOGME_FMT_FORMAT=AUTO|ON|OFF
-DLOGME_STD_FORMAT=AUTO|ON|OFF
```

Defaults are intended for repository builds: examples, tests, tools, static library, dynamic library, and install rules are enabled. Projects embedding logme as a subdirectory often disable everything they do not need:

```cmake
set(LOGME_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(LOGME_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(LOGME_BUILD_TOOLS OFF CACHE BOOL "" FORCE)
set(LOGME_BUILD_DYNAMIC OFF CACHE BOOL "" FORCE)
set(LOGME_ENABLE_INSTALL OFF CACHE BOOL "" FORCE)

add_subdirectory(external/logme)
```

When both static and dynamic targets are built from the root project, install/package rules are intentionally limited. For packaging, build the variant you intend to install.

---

## JSON configuration support

`USE_JSONCPP` is a CMake cache option, not just a manual compile definition in the current build system. It accepts three values:

- `AUTO` — use JsonCpp when `JsonCpp::JsonCpp` is found
- `ON` — require JsonCpp and fail configuration when it is not available
- `OFF` — build without JSON configuration support

Example:

```cmake
cmake -S . -B build -DUSE_JSONCPP=ON
```

When JSON support is disabled, `Logger::LoadConfiguration()` reports that JSON configuration support is not enabled.

---

## gzip compression support

`USE_ZLIB` controls gzip compression for completed file archives. It accepts the same three-state form:

- `AUTO` — enable compression when `ZLIB::ZLIB` is available;
- `ON` — require zlib and fail configuration when it is unavailable;
- `OFF` — build without gzip compression support.

Example:

```cmake
cmake -S . -B build -DUSE_ZLIB=ON
```

A configuration may still contain `"compression": "gz"` in a build without zlib, but completed files cannot actually be compressed. Use `USE_ZLIB=ON` for package builds that promise gzip archive support.

---

## Compile-time definitions used by applications

Some settings are still application-side compile definitions rather than root CMake options.

### `LOGME_INRELEASE`

Enables logging in **Release** builds.

By default, logging may be reduced or disabled in Release configurations. Defining `LOGME_INRELEASE` keeps logging calls active and routes them through the normal filtering and routing pipeline.

```cmake
target_compile_definitions(myapp PRIVATE LOGME_INRELEASE)
```

Typical use cases:

- production diagnostics
- server-side logging
- long-running services

### `USE_LOGME_SHARED`

Controls whether an application imports logme as a **shared library**.

- defined → shared library import/export path (`.dll` / `.so`)
- not defined → static library path

This definition must be consistent between logme itself and all targets that link against it.

```cmake
target_compile_definitions(myapp PRIVATE USE_LOGME_SHARED)
```

### `USE_ALLSTAT`

Enables integration with **allstat**, a companion efmsoft library for symbolic operating-system status decoding. When enabled, helpers such as `OSERR2` can expand numeric errors into names such as `ERROR_FILE_NOT_FOUND`.

```cmake
target_compile_definitions(myapp PRIVATE USE_ALLSTAT)
```

---

## Format backend selection

logme has two optional C++ formatting backends for the `fLogme...` macro family:

- `{fmt}` via `fmt::vformat`
- the standard library via `std::vformat`

The CMake options are:

```cmake
-DLOGME_FMT_FORMAT=AUTO|ON|OFF
-DLOGME_STD_FORMAT=AUTO|ON|OFF
```

`AUTO` is the normal setting. In automatic mode, logme prefers `{fmt}` when it is
available and falls back to `std::vformat` when the standard library provides a
usable implementation. If neither backend is available, the format-style macro
family is not enabled and the library still supports the traditional printf and
stream logging paths.

`ON` requests a backend explicitly. Setting both `LOGME_FMT_FORMAT=ON` and
`LOGME_STD_FORMAT=ON` at the same time is an error because only one `vformat`
backend can be selected for a build.

`OFF` disables the corresponding backend from consideration. For example, this
can be useful when testing the no-format build or when a project wants to avoid
bringing `{fmt}` into a minimal static package.

During configuration, CMake prints which formatting backend was selected. Check
that log line when validating CI artifacts or package variants.

---

## Recommended source-tree integration

Add the repository root, not an internal implementation directory. Configure the required targets before `add_subdirectory()`:

```cmake
set(LOGME_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(LOGME_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(LOGME_BUILD_TOOLS OFF CACHE BOOL "" FORCE)
set(LOGME_BUILD_DYNAMIC OFF CACHE BOOL "" FORCE)
set(LOGME_ENABLE_INSTALL OFF CACHE BOOL "" FORCE)

add_subdirectory(external/logme)

add_executable(example src/main.cpp)
target_link_libraries(example PRIVATE logme)
target_compile_features(example PRIVATE cxx_std_20)
target_compile_definitions(example PRIVATE LOGME_INRELEASE)

if(WIN32)
  target_link_libraries(example PRIVATE Ws2_32)
endif()
```

The `logme` target publishes its include directory, so do not add `logme/include` manually. The current static target does not publish `Ws2_32`; Windows consumers must link it explicitly.

The repository root also resolves the `AUTO|ON|OFF` options for JsonCpp, zlib, and the formatting backend. Adding only `external/logme/logme` bypasses that selection logic and is not the recommended integration path.

---

## Shared-library integration

Build only the dynamic target and link `logmed`:

```cmake
set(LOGME_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(LOGME_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(LOGME_BUILD_TOOLS OFF CACHE BOOL "" FORCE)
set(LOGME_BUILD_STATIC OFF CACHE BOOL "" FORCE)
set(LOGME_BUILD_DYNAMIC ON CACHE BOOL "" FORCE)
set(LOGME_ENABLE_INSTALL OFF CACHE BOOL "" FORCE)

add_subdirectory(external/logme)

add_executable(example src/main.cpp)
target_link_libraries(example PRIVATE logmed)
target_compile_features(example PRIVATE cxx_std_20)
target_compile_definitions(example
  PRIVATE
    LOGME_INRELEASE
    USE_LOGME_SHARED
)

LogmeCopyRuntime(example)
```

`USE_LOGME_SHARED` selects the import path in public headers. `LogmeCopyRuntime()` copies the DLL next to the executable on Windows and is a no-op on other platforms.

---

## Repository module integration

The repository contains `cmake/Findlogme.cmake`. This module does not search an installed system package; it locates the repository relative to itself and adds the appropriate source subdirectory.

```cmake
list(APPEND CMAKE_MODULE_PATH
  "${CMAKE_CURRENT_SOURCE_DIR}/external/logme/cmake"
)

set(USE_LOGME_SHARED OFF)
find_package(logme MODULE REQUIRED)

add_executable(example src/main.cpp)
target_include_directories(example PRIVATE ${LOGME_INCLUDE_DIR})
target_link_libraries(example PRIVATE ${LOGME_LIBRARIES})
target_compile_features(example PRIVATE cxx_std_20)
target_compile_definitions(example PRIVATE LOGME_INRELEASE)
```

When `USE_LOGME_SHARED` is true, also define it for the consuming target and arrange deployment of the shared runtime.

---

## Installed CONFIG-package integration

A package installed by the root project exports `logme::logme`. Once the dependency targets required by that installed artifact already exist, consume it as follows:

```cmake
find_package(logme CONFIG REQUIRED)

target_link_libraries(example PRIVATE logme::logme)
target_compile_features(example PRIVATE cxx_std_20)
target_compile_definitions(example PRIVATE LOGME_INRELEASE)

if(WIN32)
  target_link_libraries(example PRIVATE Ws2_32)
endif()
```

The current package config creates JsonCpp and `{fmt}` dependency targets when those features are enabled, but it does not create `ZLIB::ZLIB` or `Threads::Threads` before loading `logmeTargets.cmake`.

For a current Linux static package built with zlib support, create those targets first:

```cmake
find_package(ZLIB REQUIRED)
find_package(Threads REQUIRED)
find_package(logme CONFIG REQUIRED)

target_link_libraries(example PRIVATE logme::logme)
target_compile_features(example PRIVATE cxx_std_20)
```

Omit `ZLIB` when the installed package was built without zlib. `Threads::Threads` is relevant to the non-Windows static export. A Windows static consumer must also link `Ws2_32`. These are limitations of the current exported build metadata, not requirements of the public logging API.

---

## Notes

- logme requires **C++20** for the current build system and library implementation
- `fLogme...` formatting uses the selected `{fmt}` or `std::vformat` backend when enabled
- Logging calls are fully eliminated when disabled at build time
- When enabled, filtering happens early to minimize runtime overhead
- JSON and allstat introduce additional dependencies and should be enabled
  only when actually needed

---

## Reference Example

A complete, minimal CMake project demonstrating:

- integration of logme as a git submodule
- static linking
- logging enabled in Release builds

is available here:

https://github.com/efmsoft/logme_cmake_submodule_example

