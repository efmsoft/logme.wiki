# Console Output and Colors

logme supports colored console output on both Linux and Windows.

Color handling is designed to work correctly across different console
capabilities and operating system versions.

---

## Color Support Overview

Console color output in logme works in two modes:

1. **Classic console colors (16 colors)**
2. **ANSI / VT mode (extended formatting)**

By default, only classic console coloring is enabled.
ANSI / VT mode must be enabled explicitly.

Both modes are supported on Windows.
Linux uses ANSI sequences natively.

---

## Enabling VT Mode on Windows

To enable ANSI / VT processing on Windows, the application must explicitly
request it:

```cpp
Logme::Instance->SetEnableVTMode(true);
```

If VT mode is successfully enabled:
- ANSI escape sequences are supported
- Extended colors become available
- Text attributes such as underline and bold can be used

If VT mode is not enabled or not supported:
- Output falls back to classic console coloring
- ANSI escape sequences are automatically stripped

---

## Windows Console Behavior

### Classic Console Mode (No VT)

Even if **VT mode is not enabled**, logme still supports:

- 16-color console output
- Automatic severity-based coloring
- Colored warnings and errors

In this mode:
- Colors are applied using native Windows console APIs
- ANSI escape sequences are **not required**
- Automatic coloring works transparently

Severity-based coloring:
- **Info** — default console color
- **Warning** — yellow
- **Error / Critical** — red

This ensures that important messages are highlighted even on older
or restricted Windows consoles.

---

## Linux Console Behavior

On Linux:
- ANSI escape sequences are supported natively
- VT mode handling is not required
- Extended colors and formatting work out of the box

---

## Automatic Severity Coloring

When using the Console backend:

- **Info** messages are printed without color
- **Warning** messages are printed in yellow
- **Error and Critical** messages are printed in red

This applies regardless of whether VT mode is enabled.

---

## Manual ANSI Color Sequences

Applications may include ANSI color sequences directly in log messages.

To use predefined ANSI constants, include:

```cpp
#include <Logme/AnsiColorEscape.h>
```

Example:

```cpp
LogmeI(
  ANSI_LIGHT_GREEN "green text "
  ANSI_YELLOW "yellow "
  ANSI_RESET "normal"
);
```

When VT mode is enabled:
- Colors and attributes are rendered as specified

When VT mode is disabled:
- ANSI sequences are removed automatically

This allows applications to safely embed ANSI formatting without
worrying about console compatibility.

---

## stdout / stderr Routing

The Console backend supports flexible routing of log messages between
`stdout` and `stderr`.

This behavior is configured using the `Console` field in `OutputFlags`.

### ConsoleStream Enumeration

```cpp
enum ConsoleStream
{
  STREAM_ALL2COUT,
  STREAM_WARNCERR,
  STREAM_ERRCERR,
  STREAM_CERRCERR,
  STREAM_ALL2CERR,
};
```

### Stream Routing Behavior

- **STREAM_ALL2COUT**  
  All messages are written to `stdout`.

- **STREAM_WARNCERR**  
  Messages with severity **Warning** and higher are written to `stderr`.

- **STREAM_ERRCERR**  
  Messages with severity **Error** and higher are written to `stderr`.

- **STREAM_CERRCERR**  
  Messages with severity **Critical Error** are written to `stderr`.

- **STREAM_ALL2CERR**  
  All messages are written to `stderr`.

This allows precise control over how log output is handled by shells,
process supervisors, and log collectors.

---

## Design Goals

- Always provide readable output
- Never pollute logs with raw escape sequences
- Preserve color highlighting for important messages
- Support both legacy and modern consoles
- Allow correct stdout / stderr separation
