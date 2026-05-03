# logmectl

`logmectl` is the command-line client for the logme control server. It connects to a running process and sends runtime control commands: listing state, changing channel settings, changing levels, managing backends, and updating subsystem filters.

---

## Command line help

```text
logmectl - control a running logme instance
Copyright (c) EFM Software

Usage:
  logmectl -p <port> [-i <ip>] [--ssl] [--pass <password>] [--format text|json] <command...>

Options:
  -p, --port PORT        Connect to PORT
  -i, --ip IP            Connect to IP address (default: 127.0.0.1)
  -s, --ssl              Use TLS connection
  --pass PASSWORD        Send control password
  --format text|json     Response format
  -h, --help             Show this help

Run with "help" to see available commands.
```

If no command is specified after the connection options, the client sends `help` to the server.

---

## Examples

The examples below assume that the application started a logme control server on port `7791`, as shown by the `DynamicControl` example.

### Show server-side help

```bash
logmectl -p 7791 help
```

What happens:

- `logmectl` connects to `127.0.0.1:7791`
- it sends the `help` command
- the running application returns the list of commands supported by its embedded control server

This is the first command to run when checking which runtime controls are available in the current build.

### Request JSON response format

```bash
logmectl -p 7791 --format json subsystem
```

What happens:

- the client asks the server to return the response in JSON format
- internally the command is sent as `format json subsystem`
- this is useful for scripts that need to parse the control-server response

### Add a console backend to a channel

```bash
logmectl -p 7791 backend --channel ch1 --add console
```

What happens:

- the command targets channel `ch1`
- a `console` backend is added at runtime
- subsequent messages routed to that channel can be printed to the console without restarting the application

### Enable or disable a channel

```bash
logmectl -p 7791 channel --disable ch1
logmectl -p 7791 channel --enable ch1
```

What happens:

- the first command disables channel `ch1`
- the second command enables it again
- this can be used to reduce logging noise while debugging a running process

### Work with subsystem filters

```bash
logmectl -p 7791 subsystem --unblock-reported
logmectl -p 7791 subsystem --report s1
```

What happens:

- `--unblock-reported` allows subsystems that were reported by the running process
- `--report s1` reports subsystem `s1`
- the exact effect depends on the current subsystem filtering mode and the server-side configuration

### Connect to another host or use TLS

```bash
logmectl --ip 192.168.1.10 --port 7791 --ssl --pass secret help
```

What happens:

- the client connects to `192.168.1.10:7791`
- TLS is used for the connection
- the password is sent to the control server before executing the command

---

## See also

- [[Control Server|Control-Server]]
- [[DynamicControl example|Examples-DynamicControl]]
