# JSON Configuration Format

This page documents the JSON fields that are supported by the current parser in
`Config.cpp`, `ParseChannel.cpp`, `ParseFlags.cpp`, `ParseSubsystem.cpp`, and
backend-specific `*Config::Parse()` implementations.

The JSON loader is strict about most type mismatches. When a field is required
and missing, or present with the wrong type, `LoadConfiguration()` fails.

---

## Top-level sections

A configuration may contain the following top-level sections:

- `control`
- `home-directory`
- `flags`
- `structured_fields`
- `channels`
- `subsystems`

All of them are optional.

---

## General notes

### Section loading

`Logger::LoadConfiguration(..., section)` may load the whole document or a named
subsection, depending on the `section` argument.

### Relative paths

Backend file paths that are not absolute are resolved relative to the logger’s
home directory.

### Platform/build gating

Both channels and individual backends may contain optional gating fields:

- `platform`
- `build`

If the current platform/build does not match, that channel/backend entry is
silently skipped.

---

## `home-directory`

The `home-directory` section controls the base path used for relative log-file
names.

The `path` value is also used by the directory-size watchdog.

### `watch-dog`

The watchdog runs in its own thread and monitors the total size of files in the
home directory whose extensions match the configured list.
If the limit is exceeded, it deletes the oldest matching files that are not
currently in use by a registered `FileBackend`.

Supported fields:

- `enable` — boolean
- `max-size` — integer byte count or string with size suffix
- `check-periodicity` — integer milliseconds or string with time suffix
- `file-extension` — array of strings such as `".log"`

Important implementation detail: the watchdog only runs when all of the
following are valid:

- at least one extension is configured
- `max-size` is neither `0` nor `-1`
- `check-periodicity` is neither `0` nor `-1`

---

## `control`

The `control` object configures the built-in TCP control server.

Typical fields:

- `enable` — boolean
- `interface` — IPv4 address or `localhost`
- `port` — integer
- `pass` — optional password
- `cert` / `key` — optional PEM strings for TLS

If TLS is configured, the server accepts TLS connections only.
If `pass` is configured, clients must authenticate on each connection.

See also: [[Control Server|Control-Server]].

---

## `subsystems`

Subsystem filtering is represented by explicit lists:

- `blocked` — array of subsystem names that should be suppressed
- `allowed` — array of subsystem names that are allowed when the list is not empty

Example:

```json
{
  "subsystems": {
    "blocked": ["noise"],
    "allowed": ["http", "tls"]
  }
}
```

Semantics:

- blocked subsystems are always suppressed
- if `allowed` is not empty, only listed subsystem messages are logged
- if `allowed` is empty or absent, all non-blocked subsystem messages are logged
- messages without a subsystem are not affected by subsystem filtering

The old `block-listed` + `list` shape is still accepted for compatibility.
With `block-listed: true`, `list` is interpreted as blocked. With
`block-listed: false`, `list` is interpreted as allowed.

---

## `flags`

`flags` is an object of named flag presets. Each preset must itself be an
object. Channels then reference a preset by name via `channels[].flags`.

Example:

```json
{
  "flags": {
    "default": {
      "timestamp": "local",
      "signature": true,
      "method": true,
      "eol": true
    },
    "quiet": {
      "inherit": "default",
      "signature": false,
      "method": false
    }
  }
}
```

Supported preset fields in the current parser:

- `inherit` — string, name of another preset
- `timestamp` — `none | local | tz | utc`
- `signature` — boolean
- `location` — `none | short | full`
- `method` — boolean
- `eol` — boolean
- `errorprefix` — boolean
- `duration` — boolean
- `threadid` — boolean
- `processid` — boolean
- `channel` — boolean
- `highlight` — boolean
- `console` — `cout | warncerr | errcerr | cerrcerr | cerr`
- `disablelink` — boolean
- `transition` — boolean (`ThreadTransition`)
- `format` — `text | json | xml`

Notes:

- names are matched case-insensitively
- unknown flag names are warned about, not necessarily fatal
- `format` changes the physical representation of each record, but the other
  flags still control which fields are emitted
- `Subsystem`, `ProcPrint`, and `ProcPrintIn` are not part of the JSON parser’s
  public flag-preset surface

---

## `structured_fields`

`structured_fields` customizes field names used by JSON and XML output. It does
not affect the traditional text format.

Example:

```json
{
  "structured_fields": {
    "timestamp": "ts",
    "level": "lvl",
    "message": "msg"
  }
}
```

Supported logical field keys are:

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

Only fields present in the object are renamed. Fields not listed keep their
default names.

---

## `channels`

`channels` is an array of objects.
Each channel entry may contain:

- `name` — required string; `""` means the default channel
- `level` — optional string: `debug | info | warn | error | crit`
- `enable` — optional boolean
- `flags` — optional string; name of a preset from the `flags` section
- `link` — optional string; target channel name
- `platform` — optional string gate
- `build` — optional string gate
- `backends` — optional array of backend objects

The parser creates all channels first and resolves links afterwards.

### Backend objects

Each backend object must contain:

- `type` — backend type name

Optional per-entry gating fields:

- `platform`
- `build`

The type name is passed to `Backend::Create()`. Built-in supported types are:

- `ConsoleBackend`
- `DebugBackend`
- `FileBackend`
- `SharedFileBackend`
- `BufferBackend`
- `RingBufferBackend`

---

## Backend-specific fields

### `ConsoleBackend`

No per-backend JSON fields are currently parsed. Console queue limits and
overflow behavior are process-wide settings configured through static
`ConsoleBackend` functions, not through individual backend entries.

### `DebugBackend`

No backend-specific JSON fields are currently parsed.

### `BufferBackend`

Supported fields:

- `max-size` — integer or size string
- `policy` — `stop`, `stop-appending`, `delete`, `delete-oldest`

Behavior summary:

- `stop-appending` keeps existing buffered content and drops new data once the
  limit is reached
- `delete-oldest` removes complete oldest lines until the new message fits

### `RingBufferBackend`

Supported field:

- `max-items` — positive integer

### `FileBackend`

Supported fields:

- `file` — required string
- `append` — boolean
- `max-size` — integer or size string
- `rotation` — currently only `"daily"` has special meaning
- `max-parts` — integer

Important implementation details:

- if `rotation` is `"daily"`, the backend forces append mode internally
- file names go through `ProcessTemplate()` and may contain placeholders
- `max-parts` cleanup is applied after part changes / rotation

### `SharedFileBackend`

Supported fields:

- `file` — required string
- `max-size` — integer or size string
- `timeout` — integer or interval string

### Unknown backend-specific fields

Unsupported fields are not interpreted unless the corresponding backend parser
uses them explicitly.

---

## Replacement semantics

Loading configuration is not an in-place patch of the old graph.
The loader builds a new channel set, then replaces the live channel map.
If the default channel is not present in the configuration, logme recreates it.

This is why JSON configuration is appropriate for authoritative startup/reload
configuration, while the control server is better suited to ad-hoc live changes.
