# OutputFlags

`OutputFlags` control how a channel renders a record.
They do not change the logical existence of a record; they change its textual
representation and, in the case of `DisableLink`, one routing decision.

---

## OutputFlags Structure

```cpp
union OutputFlags
{
  uint32_t Value;

  struct
  {
    uint32_t Timestamp : 2;
    uint32_t Signature : 1;
    uint32_t Location : 2;
    uint32_t Method : 1;
    uint32_t Eol : 1;
    uint32_t ErrorPrefix : 1;
    uint32_t Duration : 1;
    uint32_t ThreadID : 1;
    uint32_t ProcessID : 1;
    uint32_t Channel : 1;
    uint32_t Highlight : 1;
    uint32_t Console : 3;
    uint32_t DisableLink : 1;
    uint32_t ThreadTransition : 1;
    uint32_t Subsystem : 1;
    uint32_t Format : 2;
    uint32_t : 8;
    uint32_t ProcPrint : 1;
    uint32_t ProcPrintIn : 1;
    uint32_t None : 1;
  };
};
```

---

## Default flags

The constructor enables these flags by default:

- `Timestamp = local`
- `Signature = true`
- `Method = true`
- `ErrorPrefix = true`
- `Highlight = true`
- `Eol = true`
- `ThreadTransition = true`
- `Format = OUTPUT_TEXT`

Notably, `Channel`, `ProcessID`, `ThreadID`, `Location`, and `Subsystem` are
**off** by default.

---

## Meaning of the main flags

- `Timestamp` — timestamp mode: `none`, `local`, `tz`, `utc`
- `Signature` — severity prefix such as `E`, `W`, `D`, `C`
- `Location` — source file/line detail level
- `Method` — `MethodName(): ` prefix in text output, or the `method` field in structured output
- `Eol` — append trailing newline
- `ErrorPrefix` — textual `Error:` / `Critical:` prefix in text output
- `Duration` — procedure duration output for `LogmeP`
- `ThreadID` / `ProcessID` — numeric IDs in the prefix or structured fields
- `Channel` — include channel name
- `Highlight` — automatic console coloring (console backend only)
- `Console` — stdout/stderr routing policy (console backend only)
- `DisableLink` — suppress propagation to the linked channel
- `ThreadTransition` — emit thread-name transition records
- `Subsystem` — include subsystem name
- `Format` — output representation: `OUTPUT_TEXT`, `OUTPUT_JSON`, or `OUTPUT_XML`

The bits `ProcPrint` and `ProcPrintIn` are procedure-internal helpers and are
not usually configured directly by users.

---

## Output format

`Format` selects the physical representation of each record:

```cpp
enum OutputFormat
{
  OUTPUT_TEXT,
  OUTPUT_JSON,
  OUTPUT_XML
};
```

`OUTPUT_TEXT` is the traditional log line format.
`OUTPUT_JSON` and `OUTPUT_XML` emit the same logical record as structured fields.
The field set is still controlled by the other `OutputFlags`: disabled fields
are not printed just because the representation is JSON or XML.

Structured output is record-oriented. A running backend writes one JSON object or
one XML `<event>` element per log record. This is intentional because normal log
files are append-only streams. If a complete JSON array or XML document is
needed later, use `logmefmt --finalize`.

See also: [[Log Output Format|Output-Format]] and [[logmefmt|Logmefmt]].

---

## Per-channel vs per-message

Channels store a base `OutputFlags` value.
For one record, an override may then add or remove individual bits:

```cpp
Logme::Override ovr;
ovr.Add.DisableLink = true;
```

Inside `Channel::Display()`, the effective flags are calculated as:

- `channel flags OR override.Add`
- then `AND NOT override.Remove`

That is why overrides are a good fit for temporary formatting/routing changes.

---

## Formatting independence across links

A routed record is formatted separately for each owner channel.
So if channel `A` links to channel `B`, the same logical record may include
channel names, timestamps, or locations differently on `A` and `B`.

This is an important design choice: links propagate records, not pre-rendered
text.

---

## JSON and control-server surface

Not every bit is exposed in every configuration surface.

- JSON flag presets expose the common user-facing flags, including `format`
- the runtime `flags` control command also exposes `subsystem`
- internal procedure bits are not part of the normal configuration surface

---

## Example

```cpp
OutputFlags flags = channel->GetFlags();
flags.Method = false;
flags.Location = Logme::DETALITY_SHORT;
flags.Format = Logme::OUTPUT_JSON;
channel->SetFlags(flags);
```
