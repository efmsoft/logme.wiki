# logmeweb

`logmeweb` is a lightweight web UI for the logme control server. It is meant for interactive runtime diagnostics: inspect the logging graph, change channel state, manage subsystem filters, work with trace points, and send manual control commands without typing every command in a terminal.

It is not a replacement for JSON configuration. Configuration describes how logging should be built. `logmeweb` changes and inspects a running process.

![screen](logmeweb.png)

---

## Starting logmeweb

From the repository root:

```bash
python -m pip install -r tools/logmeweb/requirements.txt
python tools/logmeweb/logmeweb.py
```

Then open:

```text
http://127.0.0.1:8080
```

HTTPS can also be enabled directly from the command line:

```bash
python tools/logmeweb/logmeweb.py --https
```

When `--https` is used without `--cert` and `--key`, `logmeweb` automatically generates a temporary self-signed certificate for local use.

Custom certificates are also supported:

```bash
python tools/logmeweb/logmeweb.py --https --cert server-cert.pem --key server-key.pem
```

With HTTPS enabled, the default URL becomes:

```text
https://127.0.0.1:8080
```

The tool is intentionally simple: it uses FastAPI and static HTML/CSS/JavaScript. There is no React, npm, or frontend build step.

---

## Connecting to a process

`logmeweb` connects to the same control server used by [logmectl](Logmectl). The target process must start the logme control server first.

If local discovery is enabled, `logmeweb` can show running processes that expose control metadata. A discovered entry includes process name, PID, endpoint, protocol, logme version, control protocol version, and whether authentication is required.

Discovery does not expose the password. If the control server requires a password, the user enters it in the web UI before connecting.

Manual connection is also possible by entering host, port, protocol, and password.

---

## Discovery data

The discovery endpoint returns connection metadata only. A typical response looks like this:

```json
{
  "version": 1,
  "protocolVersion": 1,
  "logmeVersion": "2.4.17",
  "pid": 12345,
  "process": "my-app",
  "control": {
    "host": "127.0.0.1",
    "port": 19090,
    "protocol": "http"
  },
  "authRequired": true
}
```

Platform endpoints:

- Windows: named pipe `\.\pipe\logme-discovery-<pid>`
- Linux: abstract Unix domain socket `logme-discovery-<pid>`
- macOS and other Unix systems: Unix domain socket `/tmp/logme-discovery-<pid>.sock`

Discovery is controlled by the `control.discovery` configuration block.

---

## Main views

### Overview

The Overview page shows runtime summary information returned by the control server. It is the first page to check after connecting because it confirms that commands are authenticated and the server is returning real data.

### Channels

The Channels page lists channels, shows channel details, and provides actions for common channel operations: create, delete, enable, disable, bind, unbind, set error channel, clear error channel, change level, and work with attached backends where supported by the control API.

### Subsystems

The Subsystems page manages blocked and allowed subsystem lists. This is the same runtime filtering model described in [Subsystems](Subsystems): blocked entries suppress matching subsystem messages, and the allowed list becomes active when it is not empty.

### Trace points

The Trace points page is for [Trace Points](Trace-Points). It lists registered trace points, shows enabled/disabled state and hit counters, supports filtering and sorting, and can enable, disable, or reset trace points by pattern.

This is usually more convenient than typing `trace` commands manually when an application has many trace points.

### Manual command

The Manual command page sends raw control commands. It is useful for commands that do not yet have a dedicated UI control or when checking server behavior directly.

---

## Authentication and TLS

If the control server was started with a password, `logmeweb` sends `auth <password>` before each control command. If TLS is configured on the server, connect with the HTTPS protocol in the target settings.

Wrong or missing passwords are reported as connection or command errors. The UI should not treat an authorization failure as valid runtime data.

---

## When to use logmeweb instead of logmectl

Use `logmectl` for scripts, terminal sessions, and repeatable command snippets.

Use `logmeweb` when you want an interactive view of a running process, especially for trace points and channel/subsystem state. The two tools use the same control server and can be used side by side.

See also [Runtime Control](Runtime-Control), [Control Server](Control-Server), and [Trace Points](Trace-Points).
