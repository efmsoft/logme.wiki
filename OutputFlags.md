# OutputFlags

`OutputFlags` describe how a channel renders a record and, in one case, how it routes that record. The structure is a `union` with a raw `uint32_t Value` and named bit fields. The raw value is used for copying, comparison, caching, and override merging; the named fields make configuration and C++ code readable.

The definition is in `include/Logme/OutputFlags.h`. The string conversion and structured field-name logic are in `OutputFlags.cpp`, and JSON parsing is in `ParseFlags.cpp`.

## Default value

The constructor enables a practical text-console default:

```cpp
OutputFlags::OutputFlags()
  : Value(0)
{
  Timestamp = true;
  Signature = true;
  Method = true;
  ErrorPrefix = true;
  Highlight = true;
  Eol = true;
  ThreadTransition = true;
}
```

Because `Timestamp` is a two-bit `TimeFormat`, assigning `true` selects `TIME_FORMAT_LOCAL`. `Format` remains zero, which is `OUTPUT_TEXT`.

The default does not enable `Channel`, `ProcessID`, `ThreadID`, `Location`, `Duration`, or `Subsystem`.

## Main fields

`Timestamp` selects timestamp mode: none, local, timezone-aware, or UTC.

`Signature` controls severity output. In text mode it produces compact level markers. In structured modes it enables the `level` field.

`Location` selects source location detail: none, short file name, or full file name.

`Method` enables method/function output.

`Eol` appends a newline to the produced record.

`ErrorPrefix` adds text prefixes for error and critical records in text mode.

`Duration` enables procedure duration output when the context contains the procedure append callback.

`ThreadID` and `ProcessID` enable thread/process identifiers. Text mode combines them in one bracketed block; structured modes emit separate numeric fields.

`Channel` enables channel name output.

`Highlight` is consumed by `ConsoleBackend` and controls console coloring.

`Console` is also console-specific. It selects stdout/stderr routing policy using `ConsoleStream` values: `cout`, `warncerr`, `errcerr`, `cerrcerr`, or `cerr` in JSON configuration.

`DisableLink` suppresses traversal of a channel link for the current record.

`ThreadTransition` enables thread-name transition output when thread names change.

`Subsystem` enables subsystem output.

`Format` selects `OUTPUT_TEXT`, `OUTPUT_JSON`, or `OUTPUT_XML`.

`ProcPrint` and `ProcPrintIn` are internal procedure-printing helpers. They are carried in the same bitset because procedure logging uses the same formatting pipeline, but they are not normal user configuration flags.

`None` marks an invalid/unapplied flag state inside context initialization. It is not a user option.

## Text, JSON, and XML

`Format` changes representation, not the logical record. If `Format` is `OUTPUT_JSON`, `Context::ApplyJson()` writes one JSON object containing only enabled fields. If it is `OUTPUT_XML`, `Context::ApplyXml()` writes one `<event>` element. `OUTPUT_TEXT` uses the prefix-style text formatter.

Structured output is still controlled by the other flags. For example, JSON mode will not include `thread_id` unless `ThreadID` is enabled.

## Per-channel flags and overrides

Each channel stores its base `OutputFlags`. When `Channel::Display()` processes a record, it copies the channel flags and then merges any override:

```cpp
flags.Value |= context.Ovr->Add.Value;
flags.Value &= ~context.Ovr->Remove.Value;
```

The same merge happens in `Context::Apply()`. This allows one record to add or remove formatting bits without changing the channel configuration.

A common example is suppressing link propagation for one record:

```cpp
Logme::Override ovr;
ovr.Add.DisableLink = true;
```

The error-channel copy uses the same idea internally.

## JSON configuration names

`ParseFlags.cpp` accepts these names in the `flags` section:

```json
{
  "flags": {
    "verbose": {
      "timestamp": "utc",
      "signature": true,
      "location": "short",
      "method": true,
      "threadid": true,
      "processid": true,
      "channel": true,
      "subsystem": true,
      "format": "text",
      "eol": true
    }
  }
}
```

The parser lowercases flag names before matching. Boolean fields must be JSON booleans. Enum-like fields must be strings.

Supported values:

- `timestamp`: `none`, `local`, `tz`, `utc`
- `location`: `none`, `short`, `full`
- `console`: `cout`, `warncerr`, `errcerr`, `cerrcerr`, `cerr`
- `format`: `text`, `json`, `xml`

A flag preset can inherit another preset with `inherit`. The parent must already exist in the parsed map.

## String representation

`OutputFlags::ToString()` produces a readable list of enabled flags. It includes enum arguments for timestamp, location, and console policy, for example `Timestamp:UTC` or `Console:warncerr`. This is diagnostic output; it is not the JSON parser format.

## Structured field names

The functions `SetOutputFieldName()`, `SetOutputFieldNames()`, `GetOutputFieldName()`, and `ResetOutputFieldNames()` control the names used by JSON and XML output. They are global, not per-channel. Updating them creates a new internal `OutputFieldNames` object and publishes it atomically.

Default names are `timestamp`, `level`, `process_id`, `thread_id`, `channel`, `subsystem`, `file`, `line`, `method`, `message`, and `duration`.

## Practical guidance

Use channel flags for stable output policy: console-friendly text for the default channel, structured JSON/XML for file channels, or diagnostic verbose output for a temporary channel.

Use overrides for exceptions: one message without a link, one message with location enabled, or one function-tracing message with procedure-specific fields.

Do not treat `OutputFlags` as a filtering mechanism. Except for `DisableLink`, flags decide representation. Filtering is handled by level filters, subsystem filters, display filters, and logger condition callbacks.
