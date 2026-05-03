# Log Output Format

logme records have a stable logical set of fields. The physical representation is
selected by `OutputFlags::Format`:

- `OUTPUT_TEXT` — traditional one-line text output
- `OUTPUT_JSON` — one JSON object per event
- `OUTPUT_XML` — one XML `<event>` element per event

Individual fields are still enabled, disabled, or formatted through the other
`OutputFlags` bits. Changing `Format` does not force every possible field to be
printed.

---

## Text output

The logical order of fields in a text log message is:

```text
<time><signature><[proc:thread]><{channel_name}><#subsystem><location><error prefix><code_method><message><eol>
```

Not all fields are always present. Their presence depends on `OutputFlags`.

---

## Structured output

In JSON and XML modes, each enabled part of the record is written as a named
field instead of being concatenated into a text prefix. The default field names
are:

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

Field names can be changed with `SetOutputFieldName()` or with the
`structured_fields` JSON configuration section.

Structured output is append-friendly. A log file written directly by a backend is
a stream of independent JSON objects or XML `<event>` elements, not necessarily a
complete JSON array or a single XML document. Use `logmefmt --finalize` when a
standalone JSON or XML document is required.

Example JSON record:

```json
{"timestamp":"2026-05-03 10:34:01:644","level":"info","channel":"","method":"PrintMessage","message":"json format"}
```

Example XML record:

```xml
<event><timestamp>2026-05-03 10:34:01:644</timestamp><level>info</level><channel></channel><method>PrintMessage</method><message>xml format</message></event>
```

---

## Field Description

### Time

Timestamp of the log message.

Controlled by `OutputFlags.Timestamp` using `TimeFormat`:

```cpp
enum TimeFormat
{
  TIME_FORMAT_NONE,
  TIME_FORMAT_LOCAL,
  TIME_FORMAT_TZ,
  TIME_FORMAT_UTC,
};
```

In structured output this becomes the `timestamp` field.

---

### Signature / level

In text output, severity is printed as a compact signature:

- `D` — Debug
- *(empty)* — Info
- `W` — Warning
- `E` — Error
- `C` — Critical Error

Info messages intentionally have no signature in text output to reduce visual
noise. In structured output the same logical value is written as the `level`
field.

Controlled by `OutputFlags.Signature`.

---

### [proc:thread]

Process and thread identifier.

- Printed only if `ThreadID` or `ProcessID` is enabled
- Text format: `[proc:thread]`
- Either part may be omitted
- Structured fields: `process_id` and `thread_id`

#### Thread Naming and Transitions

Threads may be assigned names.
If a thread name is set using `SetThreadName`, the first log entry shows a transition:

```text
:380 -> StartIO
```

When a name is removed:

```text
:StartIO -> 380
```

This behavior is controlled by `OutputFlags.ThreadTransition`.

---

### {channel_name}

Name of the channel specified by the user when emitting the log message.

This may differ from the channel that actually outputs the message,
due to linked channels and routing.

Controlled by `OutputFlags.Channel`.

---

### #subsystem

Name of the subsystem associated with the log message.

Subsystems allow logical grouping of messages independently of channels.
They can be enabled or disabled selectively.

Controlled by `OutputFlags.Subsystem`.

---

### Location

Source code location where the message was emitted.

Controlled by `OutputFlags.Location` using `Detality`:

```cpp
enum Detality
{
  DETALITY_NONE,
  DETALITY_SHORT,
  DETALITY_FULL
};
```

- `NONE` — not printed
- `SHORT` — module name and line
- `FULL` — full path and line

Text output prints it as:

```text
file:line
```

Structured output writes it as `file` and `line` when both parts are available.

---

### Error Prefix

Automatically prepended for error-level messages in text output:

- `Error: `
- `Critical: `

Controlled by `OutputFlags.ErrorPrefix`.

Structured output already has a separate `level` field, so consumers should not
need to parse this text prefix.

---

### Code Method

Name of the method that emitted the log message.

Text output prints it as:

```text
MethodName():
```

Structured output writes only the method name to the `method` field.

Controlled by `OutputFlags.Method`.

#### Method name shortening

When `OutputFlags.Method` is enabled, the method name inserted into the log line
may become very long (for example, due to namespaces and template parameters).
If the same long prefix is repeated on every line, it can significantly bloat
log size and reduce readability.

To address this, a channel can be configured with a *shortener table*.
During formatting, the method name text is scanned and configured replacements
are applied (long text → short alias). This operation is designed to be very fast
and does not perform memory allocations in the replacement hot path.

Example:

```cpp
static const Logme::ShortenerPair shorteners[] =
{
  {"nghttp2::DirectReader", "[dreader]"},
  {"Syncme::Socket", "[skt]"},
  {nullptr, nullptr}
};

pch->SetShortenerPair(shorteners);
```

Result:

```text
2026-02-12 21:12:08:950   [:Autodetect] [skt]::SetOptions(): server: TCP_NODELAY was set to true
2026-02-12 21:13:17:278   [:RSVal] [dreader]::Read(): 1: sent 1554 (remains 0)
```

---

### Message

The actual user-provided log message.

For text-to-structured conversion, `logmefmt` tries to parse a text log line back
into the same logical fields. If the text line does not match the known logme
prefix pattern, the whole line is preserved as `message`.

---

### EOL

End-of-line character.

Controlled by `OutputFlags.Eol`.
