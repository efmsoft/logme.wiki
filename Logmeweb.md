# logmeweb

`logmeweb` is a lightweight web UI for the logme control server. It is meant for interactive runtime diagnostics: inspect the logging graph, change channel state, manage subsystem filters, work with trace points, and send manual control commands without typing every command in a terminal.

It is not a replacement for JSON configuration. Configuration describes how logging should be built. `logmeweb` changes and inspects a running process.

![screen](logmeweb.png)

---

## Requirements

`logmeweb` is a Python web application built with FastAPI and Uvicorn. It has no React, npm, or frontend build step.

Recommended runtime:

```text
Python 3.9 or newer
```

Install the Python dependencies from the repository root:

```bash
python -m pip install -r tools/logmeweb/requirements.txt
```

Check the interpreter before starting the server:

```bash
python --version
```

If the machine has an older system Python, do not replace `/usr/bin/python`. Install a newer Python side by side and run `logmeweb` through a virtual environment. For example, on a CentOS 7 host that provides `isp-python39` through ISPmanager:

```bash
sudo yum install -y isp-python39
/opt/ispmanager/python3.9/bin/python3.9 --version

cd /path/to/logme
/opt/ispmanager/python3.9/bin/python3.9 -m venv .venv-logmeweb
source .venv-logmeweb/bin/activate
python -m pip install --upgrade pip
python -m pip install -r tools/logmeweb/requirements.txt
```

The important rule is to keep the system Python untouched and start `logmeweb` using the interpreter from the virtual environment.

---

## Starting logmeweb

From the repository root:

```bash
python tools/logmeweb/logmeweb.py
```

Then open:

```text
http://127.0.0.1:8080
```

The web UI host and port can be changed from the command line. Use `0.0.0.0` when the UI must listen on all interfaces:

```bash
python tools/logmeweb/logmeweb.py --host 127.0.0.1 --port 8080
python tools/logmeweb/logmeweb.py --host 0.0.0.0 --port 8080
python tools/logmeweb/logmeweb.py --host 192.168.1.10 --port 8080
```

For non-local access, use HTTPS and a web UI password:

```bash
python tools/logmeweb/logmeweb.py \
  --host 0.0.0.0 \
  --port 8443 \
  --https \
  --cert /path/to/fullchain.pem \
  --key /path/to/privkey.pem \
  --password "your-web-password"
```

HTTPS can also be enabled without explicit certificate files:

```bash
python tools/logmeweb/logmeweb.py --https
```

When `--https` is used without `--cert` and `--key`, `logmeweb` automatically generates a temporary self-signed certificate for local use. The generated certificate is valid for `localhost`, `127.0.0.1`, and `::1`. If an explicit IP address is passed with `--host`, that IP address is also added to the certificate SAN list.

For `--host 0.0.0.0` or `--host ::`, use an explicit certificate. Browsers connect to a real host name or IP address, not to the unspecified bind address.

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

### Logs

The Logs page browses and reads log files exposed by the target control server. It uses the `logs` control command and remains limited to the target process home directory and configured log file extensions.

### Manual command

The Manual command page sends raw control commands. It is useful for commands that do not yet have a dedicated UI control or when checking server behavior directly.

---

## Web UI authentication

There are two separate authentication layers:

- `logmeweb --password ...` protects the browser UI itself.
- the target logme control server may also require a control password; `logmeweb` sends `auth <password>` before control commands when the target password is configured in the connection form.

If `logmeweb` is started without `--password`, the UI is open to anyone who can reach the web server. This is acceptable for local-only use, but it is not suitable for a web UI bound to an external interface.

Start the web UI with authentication enabled:

```bash
python tools/logmeweb/logmeweb.py \
  --host 0.0.0.0 \
  --port 8443 \
  --https \
  --cert /path/to/fullchain.pem \
  --key /path/to/privkey.pem \
  --password "your-web-password"
```

With `--password`, navigation to `/` shows the login page until a valid session exists. The session cookie is:

- random; it does not contain the password
- `HttpOnly`
- `SameSite=Lax`
- `Secure` when HTTPS is enabled
- stored only in server memory
- bound to the client identity and User-Agent
- expired after the configured inactivity timeout

Failed login attempts from the same client are temporarily blocked. The error message intentionally does not reveal whether the password was close or valid.

Useful options:

```bash
python tools/logmeweb/logmeweb.py --password 1234 --session-timeout-minutes 480
python tools/logmeweb/logmeweb.py --password 1234 --login-max-failures 5 --login-block-seconds 60 --login-max-block-seconds 300
```

### Reverse proxy and CDN deployments

When `logmeweb` is accessed through nginx, Apache, Cloudflare, or another reverse proxy, the TCP peer address seen by the application may be the proxy address, not the browser address. Since sessions are bound to the client identity, this can break login if different requests arrive through different proxy nodes.

Use `--trust-proxy-headers` only when `logmeweb` is behind a trusted proxy that strips or overwrites client-supplied forwarding headers:

```bash
python tools/logmeweb/logmeweb.py \
  --host 0.0.0.0 \
  --port 2053 \
  --https \
  --cert /path/to/fullchain.pem \
  --key /path/to/privkey.pem \
  --password "your-web-password" \
  --trust-proxy-headers
```

With this option, `logmeweb` can use these headers to identify the browser client:

- `CF-Connecting-IP`
- `True-Client-IP`
- `X-Real-IP`
- the first address from `X-Forwarded-For`
- `Forwarded: for=...`

Do not enable this option for direct public access unless a trusted proxy controls these headers. Otherwise a client could spoof its source identity.

Cloudflare proxies only a limited set of HTTPS ports. If the DNS record is proxied through Cloudflare, use one of Cloudflare's supported HTTPS ports, such as `443`, `2053`, `2083`, `2087`, `2096`, or `8443`, or disable proxying for a dedicated management subdomain.

### Reverse proxy example

A common production layout is:

```text
browser -> HTTPS reverse proxy -> http://127.0.0.1:8080 logmeweb
```

In that layout, start `logmeweb` on loopback:

```bash
python tools/logmeweb/logmeweb.py \
  --host 127.0.0.1 \
  --port 8080 \
  --password "your-web-password" \
  --trust-proxy-headers
```

The public TLS certificate is then handled by the reverse proxy.

---

## Logs tab

The Logs tab provides a read-only log viewer for files exposed by the target process through the logme control server. It is intended for the common production scenario where the application and `logmeweb` run on the same host and the browser connects to `logmeweb` remotely.

The target process, not `logmeweb`, defines which files are visible. The control server exposes only files below the configured `home-directory` and only files with log extensions from `home-directory.watch-dog.file-extension`.

Example configuration:

```json
{
  "home-directory": {
    "path": "{%HOME}",
    "watch-dog": {
      "enable": false,
      "max-size": "100GB",
      "check-periodicity": "10min",
      "file-extension": [
        ".log",
        ".nlb",
        ".nlr",
        ".b64",
        ".dat",
        ".csv"
      ]
    }
  }
}
```

If the target process does not configure file extensions, the control command falls back to common logme extensions:

```text
.log .nlb .nlr .b64 .dat .csv
```

The Logs tab supports:

- browsing folders and files under the target home directory
- filtering files and folders by name
- opening a selected log from the beginning
- progressive loading in bounded chunks so large logs do not block the UI
- downloading the selected log
- switching long-line wrapping on or off
- top/bottom or side-by-side layout
- search inside the loaded text with previous/next match navigation
- severity highlighting for logme text lines

For logme text output, the level is read from the compact level marker after the timestamp:

```text
2026-05-12 01:29:51:261   [:1258] Manager(): RDS Manager started
2026-05-12 01:29:51:261 D [:1258] Manager(): MachineGuid: ...
2026-05-12 02:31:56:212 W [:1276] OnOpen(): forwarded: ...
2026-05-12 02:31:56:212 E [:1276] ParseForwarded(): Address ...
2026-05-12 02:31:56:212 C [:1276] ParseForwarded(): AcceptIP ...
```

The empty marker is treated as `INFO`; `D`, `W`, `E`, and `C` are treated as debug, warning, error, and critical.

The file browser is deliberately restricted. It is not a general-purpose remote file manager and does not accept absolute paths or paths that escape the target home directory.

---

## When to use logmeweb instead of logmectl

Use `logmectl` for scripts, terminal sessions, and repeatable command snippets.

Use `logmeweb` when you want an interactive view of a running process, especially for trace points and channel/subsystem state. The two tools use the same control server and can be used side by side.

See also [Runtime Control](Runtime-Control), [Control Server](Control-Server), and [Trace Points](Trace-Points).
