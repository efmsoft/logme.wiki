# Log Output Format

logme has one logical record model and several physical representations. The physical representation is selected by `OutputFlags::Format` in `Context::Apply()`:

- `OUTPUT_TEXT`
- `OUTPUT_JSON`
- `OUTPUT_XML`

The format flag does not automatically enable all fields. It only changes how the currently enabled fields are written. Timestamp, level, process id, thread id, channel name, subsystem, file, line, method, message, and duration are still controlled by the other `OutputFlags` bits.

## Text output

Text output is the traditional log line. `Context::Apply()` builds it from enabled pieces in a fixed order: timestamp, signature, process/thread block, channel name, subsystem, source location, error prefix, method, message, optional duration, and optional end-of-line.

The exact line depends on flags. With default flags, the default channel prints timestamp, severity signature when applicable, method name, error prefix for error/critical records, highlighting for console output, newline, and thread-transition support. It does not print channel name, process id, thread id, file location, or subsystem unless those flags are enabled.

Info messages have no visible signature in the compact text form. Debug, warning, error, and critical messages use `D`, `W`, `E`, and `C`.

## JSON output

`Context::ApplyJson()` writes one JSON object per record. It escapes strings with JSON rules, trims trailing whitespace from timestamp and subsystem values where needed, and writes numeric process/thread/line fields as numbers.

A typical JSON record may look like this:

```json
{"timestamp":"2026-05-03 10:34:01:644","level":"info","channel":"","method":"PrintMessage","message":"json format"}
```

This is a record, not an array element managed by a global JSON writer. If a file backend writes many records in JSON mode, the file is a stream of JSON objects, usually one per line when `Eol` is enabled.

## XML output

`Context::ApplyXml()` writes one `<event>` element per record. Field values are escaped with XML rules.

Example:

```xml
<event><timestamp>2026-05-03 10:34:01:644</timestamp><level>info</level><channel></channel><method>PrintMessage</method><message>xml format</message></event>
```

As with JSON, runtime XML output is record-oriented. A log file is a stream of `<event>` elements, not a single document with one root element unless a post-processing tool wraps it.

## Structured output is append-friendly

The code deliberately does not keep a full JSON array or XML document open while the application runs. Doing that would require global coordination, buffering, or rewriting closing bytes. logme backends are append-oriented, so structured runtime output is also append-oriented.

Use `logmefmt --finalize` when a standalone JSON or XML document is needed. That is the correct layer for wrapping already written records into a final document.

## Field names

Default structured field names are stored in `OutputFlags.cpp`:

- `timestamp`
- `level`
- `process_id`
- `thread_id`
- `channel`
- `subsystem`
- `file`
- `line`
- `method`
- `message`
- `duration`

They can be changed with `SetOutputFieldName()`, `SetOutputFieldNames()`, or the `structured_fields` JSON section. These names affect JSON and XML only.

## Field behavior

### Timestamp

`Timestamp` is a two-bit field interpreted as `TimeFormat`: `none`, `local`, `tz`, or `utc`. `Context::InitTimestamp()` caches the formatted timestamp per millisecond using static storage and a mutex, so timestamp formatting is not fully repeated for every record at the same millisecond.

In `tz` mode the timestamp is converted to a `T` form with a timezone offset suffix.

### Level

Text mode uses compact signatures. Structured mode writes string values from `GetStructuredLevelName()`:

- `debug`
- `info`
- `warn`
- `error`
- `critical`
- `unknown`

### Process and thread

In text mode, process and thread identifiers are written into one bracketed block when `ProcessID` or `ThreadID` is enabled. In structured modes they are separate numeric fields.

Thread names are channel data. `Context::InitThreadProcessID()` asks the current channel for the thread name and, when `ThreadTransition` is enabled, may also show a stored transition from the previous thread name. If the channel is linked, it can also check the linked channel for transition data.

### Channel

When enabled, text output prints the channel name in braces. Structured output writes the channel field. The default channel name is the empty string, because `CreateDefaultChannelLayout()` constructs it with `nullptr` as the name.

### Subsystem

Subsystem ids are packed into an 8-byte value. Text output prints them as `#%.8s`. Structured output copies up to 8 bytes into a temporary string and trims trailing whitespace.

### Source location and method

`Location` controls file/line output. `none` suppresses it, `short` uses the shortened file name, and `full` uses the full file name. In structured output, `file` and `line` are separate fields.

`Method` controls the method/function prefix in text mode and the `method` field in structured modes. Before printing, method names can be passed through channel and override shortener rules. See [Utility Helpers](Utility-Helpers#method-name-shorteners) for `ShortenerAdd()` and `SetShortenerPair()`.

### Message

The message is always written. It is the formatted user text stored in the `Context` buffer. JSON and XML escaping are applied only in structured modes.

### Duration

Duration appears when `Duration` is enabled and a procedure append callback is present. This is used by function tracing/procedure logging. In structured output it becomes the `duration` field.

### End-of-line

`Eol` appends `\n` after text, JSON, or XML output. Disabling it is possible, but most backends and tools are easier to use when each record ends with a newline.

## Console-only flags

`Highlight` and `Console` live in `OutputFlags`, but their meaning belongs to `ConsoleBackend`. They do not change JSON/XML field selection. `Highlight` controls console coloring, and `Console` chooses stdout/stderr routing policy.

## Interaction with overrides

A channel has base flags. For one record, an `Override` can add and remove bits. `Context::Apply()` merges the override before formatting. `Channel::Display()` also merges the override before deciding whether `DisableLink` is set. This is why the same override mechanism can change both representation and one routing decision.
