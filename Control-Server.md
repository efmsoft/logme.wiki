# Control Server

logme can run a built-in TCP control server for inspecting and modifying the
live logging graph without restarting the process.

The protocol is line-based and is used by the bundled `logmectl` utility.
The implementation lives in `Control.cpp` plus the `Command/Cmd*.cpp` files.

---

## What the control server can and cannot do

The control server can:

- list existing channels
- inspect one channel in detail
- create, delete, enable, and disable channels
- get/set a channel’s filter level
- get/set a channel’s output flags
- add or delete a backend by type
- manage subsystem blocked/allowed policy
- wrap command output as JSON

It does **not** expose the full JSON configuration language.
In particular, adding a backend at runtime creates it with default settings.
For example, `backend --add file` does not let you specify the file path or
rotation policy.

---

## Enabling the server

### From JSON configuration

```json
{
  "control": {
    "enable": true,
    "interface": "127.0.0.1",
    "port": 9010,
    "pass": "secret"
  }
}
```

### From C++ code

```cpp
Logme::ControlConfig c{};
c.Enable = true;
c.Port = 9010;
c.Interface = /* IPv4 address */;
c.Password = "secret";

logger.StartControlServer(c);
```

To stop it:

```cpp
logger.StopControlServer();
```

---

## TLS and authentication

If certificate/key material is configured, the server accepts TLS connections
only.

If a password is configured, most commands require a per-connection `auth`
command before normal use.

Client-side helpers:

- `logmectl --ssl`
- `logmectl --pass <password>`

---

## Using `logmectl`

```text
logmectl -p <port> [-i <ip>] [--ssl] [--pass <password>] [--format text|json] <command...>
```

Examples:

```text
logmectl -p 9010 help
logmectl -p 9010 list
logmectl -p 9010 channel logme
logmectl -p 9010 level --channel logme debug
logmectl -p 9010 flags --channel logme timestamp=utc signature=off
```

---

## Command reference

Command names are case-insensitive.

### `help`

Prints the built-in command summary.

### `list`

Lists channels.
The default channel is shown as `<default>` in text mode.

### `channel`

```text
channel [name]
channel --create <name>
channel --delete <name>
channel --enable <name>
channel --disable <name>
```

Observed behavior from the implementation:

- `channel [name]` on no argument inspects the default channel
- deleting the default channel is rejected
- inspection output includes status, access count, flags, level, optional link,
  and attached backends

### `level`

```text
level [--channel <name>] [debug|info|warn|error|critical]
```

Notes:

- if no channel is given, the default channel is used
- accepted aliases include `information`, `warning`, `err`, and `crit`
- without a level argument, the command reports the current level

### `flags`

```text
flags [--channel <name>] [flag[=value] ...]
```

Without extra arguments, this reports the current bitmask and flag names.
With arguments, it updates the channel’s `OutputFlags`.

Supported runtime flag names include:

- `timestamp`
- `signature`
- `location`
- `method`
- `eol`
- `errorprefix`
- `duration`
- `threadid`
- `processid`
- `channel`
- `highlight`
- `console`
- `disablelink`
- `transition`
- `subsystem`

This runtime surface is slightly wider than the JSON flag parser because the
control command also exposes the `subsystem` bit.

### `backend`

```text
backend [--channel <name>] --add <type>
backend [--channel <name>] --delete <type>
```

Type names are case-insensitive and accept common aliases such as `console`,
`debug`, `file`, `sharedfile`, and `buffer`.

Important limitation: runtime-created backends use their default constructor
configuration only.

### `subsystem`

```text
subsystem
subsystem --block <name>
subsystem --unblock <name>
subsystem --allow <name>
subsystem --disallow <name>
subsystem --clear-blocked
subsystem --clear-allowed
subsystem --clear
subsystem --check <name>
```

The command manages two explicit subsystem filter lists:

- blocked subsystems are suppressed
- allowed subsystems form an allow-list when the list is not empty
- blocked subsystems have priority over allowed subsystems

### `auth`

### `auth`

```text
auth <password>
```

Authenticates the current connection when a password is configured.

### `format`

```text
format json <command...>
format text <command...>
```

Wraps a single command in the requested response format.
`logmectl --format json ...` uses this automatically.

---

## JSON wrapper output

When `format json` is used, the server returns a wrapper object with:

- `ok`
- `error`
- `data.text`

Some commands also add parsed fields, for example:

- `list` -> `data.channels`
- `level` -> `data.level`
- `flags` -> `data.value`, `data.names`
- `subsystem` -> `data.blockedSubsystems`, `data.allowedSubsystems`

---

## Operational notes

- the control server is excellent for live diagnostics and temporary changes
- it is not a replacement for full configuration management
- `backend --add file` is often useful only if the channel already has an
  acceptable default file-backend configuration in your build/environment

---

## Security notes

The implementation is intentionally lightweight. Treat it as an operations/debug
interface for trusted environments.

Recommendations:

- bind to loopback unless remote access is truly required
- enable TLS and authentication for any non-local use
- do not expose the port directly to untrusted networks
