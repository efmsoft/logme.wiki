# Console Output and Colors

logme supports colored console output on both Linux and Windows.

Color handling is designed to work correctly across different console
capabilities and operating system versions.

---

## Color Support Overview

Console color output in logme works in two modes:

1. **Classic console colors (16 colors)**
2. **ANSI / VT mode (extended formatting)**

Both modes are supported on Windows.
Linux uses ANSI sequences natively.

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

### VT (ANSI) Mode

On modern versions of Windows, logme may enable:

```
ENABLE_VIRTUAL_TERMINAL_PROCESSING
```

When VT mode is active:
- ANSI escape sequences are supported
- Extended colors become available
- Text attributes such as underline and bold can be used

If VT mode is unavailable or disabled:
- ANSI escape sequences are automatically stripped
- Output remains clean and readable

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

## Design Goals

- Always provide readable output
- Never pollute logs with raw escape sequences
- Preserve color highlighting for important messages
- Support both legacy and modern consoles
