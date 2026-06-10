# Security Considerations

This section describes security‑related features and recommendations for **logme**.

## Control Server

The control server is designed for runtime management of logme: backends, channels, flags, subsystem filters, trace points, and other live diagnostics.

Currently, the following security mechanisms are supported:

- **TLS encryption** for all control server connections
- **Authentication via the `AUTH` command**

Even with TLS enabled, the control server **must only be exposed in trusted environments** (for example, localhost, VPN, or protected management networks). It is not intended to be publicly accessible. This applies equally to `logmectl` and [logmeweb](Logmeweb), because both tools can change the behavior of a running process.

`logmeweb` local discovery exposes connection metadata such as PID, process name, endpoint, protocol, and whether authentication is required. It does not expose the control password.

## logmeweb Web UI

`logmeweb` has its own optional web UI authentication. This is separate from the target control server password.

For local use on `127.0.0.1`, `logmeweb` may be started without a web UI password. For any bind address reachable from another machine, start it with HTTPS and `--password`:

```bash
python tools/logmeweb/logmeweb.py \
  --host 0.0.0.0 \
  --port 8443 \
  --https \
  --cert /path/to/fullchain.pem \
  --key /path/to/privkey.pem \
  --password "your-web-password"
```

When deployed behind a trusted reverse proxy or CDN, use `--trust-proxy-headers` so the session is bound to the real browser client rather than to the proxy socket address. Do not enable this option for direct public access unless the proxy strips or overwrites forwarding headers.

The Logs tab is also security-sensitive. It is read-only and restricted to the target process home directory and configured log extensions, but log files may contain operational or customer data. Treat access to `logmeweb` as access to production diagnostics.

## Environment Control

Environment control is disabled by default. logme reads `LOGME_CONTROL` and related variables only when the application explicitly calls `Logger::ApplyEnvironmentControl()`.

This is a security boundary: an environment variable must not be able to enable environment control by itself. Do not add a JSON switch that silently enables this behavior. The application code should decide whether the process environment is trusted enough for startup control commands.

When enabling environment control, prefer `ControlPolicy::Safe()` unless the launch environment is fully trusted. Use `Diagnostic()` or `Full()` only for controlled service-manager, CI, or developer workflows.

Environment command failures and policy rejections are logged through `CHINT`. Avoid logging full command text at high levels when commands may contain paths or operational details.

See [Environment Control](Environment-Control) and [Control Policies](Control-Policies).

## Log Obfuscation on Disk

logme supports **on‑disk log obfuscation** to protect log files from offline analysis.

The obfuscation mechanism is enabled by setting a secret key at runtime:

```cpp
Logger::SetObfuscationKey(key);
```

Once enabled, all log records written to disk are stored in obfuscated form. This protects sensitive information even if log files are copied or accessed outside the running system.

## Compile‑Time Obfuscation of Format Strings

In addition to runtime log obfuscation, logme supports **compile‑time obfuscation of format strings** using the `OBF` macro.

When `OBF` is used, string literals are not stored in plain text inside the binary and cannot be found by simple static analysis (for example, by searching the executable file).

Example:

```cpp
LogmeI(OBF("This line cannot be found when viewing the exe"));
```

This mechanism is intended to protect sensitive log messages, internal protocol details, and diagnostic strings from reverse engineering.

## Summary

Together, these mechanisms provide multiple layers of protection:

- Encrypted and authenticated control channel
- Obfuscated log data at rest
- Hidden format strings in compiled binaries

They are designed to reduce the attack surface and limit information disclosure, especially in production and customer environments.

