# Console Output and Colors

logme supports colored console output on both Linux and Windows.

## ANSI Color Support

logme uses ANSI escape sequences for color output.

- On Linux, ANSI sequences are supported natively
- On Windows, ANSI sequences are used when VT mode is enabled

When VT processing is not available, ANSI sequences are automatically stripped.

## Windows VT Processing

On supported versions of Windows, logme enables:

- ENABLE_VIRTUAL_TERMINAL_PROCESSING

This allows ANSI escape sequences to be written directly to the console.

## Automatic Severity Coloring

When writing to the console backend:

- Info messages are printed without color
- Warning messages are printed in **yellow**
- Error and Critical messages are printed in **red**

Colors are applied automatically based on severity level.

## Manual ANSI Sequences

Applications may include ANSI sequences directly in log messages.

If VT processing is disabled, such sequences are removed automatically to avoid
polluting the output.
