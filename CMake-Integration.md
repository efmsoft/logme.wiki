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
separate component. C projects include the same public header:

```c
#include <Logme/Logme.h>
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

## Static Library Integration

To build logme as a static library, add the **static library subdirectory**
explicitly.

If the repository is cloned as:

```
<repo-root>/logme
```

then the static library is located at:

```
logme/logme
```

### Using `add_subdirectory`

```cmake
add_subdirectory(logme/logme)

add_executable(example src/main.cpp)

target_link_libraries(example
  PRIVATE
    logme
)

# logme headers
target_include_directories(example
  PRIVATE
    logme/logme/include
)

# Enable logging in Release builds
target_compile_definitions(example
  PRIVATE
    LOGME_INRELEASE
)

# Windows sockets required by logme control server
if (WIN32)
  target_link_libraries(example PRIVATE Ws2_32)
endif()
```

This is the **recommended approach** for most projects.

---

## Shared Library Integration

To build logme as a shared library, add the **dynamic subdirectory**:

```
logme/dynamic
```

Example:

```cmake
add_compile_definitions(USE_LOGME_SHARED)
add_subdirectory(logme/dynamic)

add_executable(example src/main.cpp)

target_link_libraries(example
  PRIVATE
    logme
)
```

On Windows, this ensures correct `__declspec(dllexport / dllimport)` handling.

---

## Integration via Root `CMakeLists.txt`

The repository root contains a top-level `CMakeLists.txt` that can be added via:

```cmake
add_subdirectory(logme)
```

This works, but in practice it is often preferable to include
`logme/logme` or `logme/dynamic` explicitly to avoid building
unneeded targets.

---

## Integration via `find_package`

The repository provides a CMake module:

```
cmake/Findlogme.cmake
```

You can enable module-based discovery by adding the `cmake` directory
to `CMAKE_MODULE_PATH`:

```cmake
set(CMAKE_MODULE_PATH
  ${CMAKE_MODULE_PATH}
  <path_to_logme_repo>/cmake
)

find_package(logme MODULE)
```

This allows integrating logme as an external dependency without
`add_subdirectory`.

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

