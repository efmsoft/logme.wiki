# How to Run Live Diagnostics Without Restarting

This runbook describes a controlled diagnostic session against a running process.

The goal is not to permanently reconfigure logging. The goal is to enable only the missing diagnostics, reproduce the problem, collect evidence, and restore the normal state.

---

## 1. Expose the control server deliberately

The simplest local-only JSON configuration is:

```json
{
  "control": {
    "enable": true,
    "interface": "loopback",
    "port": 7791,
    "discovery": {
      "enable": true,
      "namePrefix": "logme-discovery-"
    }
  }
}
```

The JSON `control` block configures the built-in TCP server and local discovery metadata. Password and TLS are configured through application code or other supported runtime paths, not through this JSON block.

Prefer loopback unless remote control is an explicit operational requirement.

---

## 2. Verify connectivity and inspect current state

```bash
logmectl -p 7791 help
logmectl -p 7791 list
logmectl -p 7791 channel http
logmectl -p 7791 subsystem
```

Record the relevant starting state before changing it. Runtime control is operational and non-transactional; it does not automatically restore previous values.

---

## 3. Choose the narrowest control mechanism

Use a channel level when the complete route should become more verbose:

```bash
logmectl -p 7791 channel --enable http
logmectl -p 7791 level --channel http debug
```

Use a subsystem level when routing should remain unchanged and only one functional tag needs another threshold:

```bash
logmectl -p 7791 subsystem --set-level DSL DEBUG
```

Use an allow/block filter when records from a subsystem should be completely included or excluded:

```bash
logmectl -p 7791 subsystem --block noise
logmectl -p 7791 subsystem --allow tls
```

Use a trace point when only one dormant call site should begin producing records:

```bash
logmectl -p 7791 trace enable '*WorkerLoop*'
```

Do not lower an entire channel to Debug when one subsystem override or trace point answers the question.

---

## 4. Add a temporary destination only when required

A channel may be enabled and verbose but still have no destination useful to the operator. Add a temporary console backend:

```bash
logmectl -p 7791 backend --channel http --add console
```

A ring buffer is useful when the last N events matter more than continuous output:

```bash
logmectl -p 7791 backend --channel http --add ring --max-items 200
```

Detailed production file policy belongs in JSON configuration. A runtime-added backend uses runtime command options and should not be treated as the permanent file lifecycle configuration.

---

## 5. Reproduce one representative interval

Keep the diagnostic interval bounded:

```text
1. enable the narrow diagnostic scope
2. note the start time
3. reproduce the problem once or for a defined interval
4. collect logs and counters
5. disable the temporary scope
```

This limits disk growth, console noise, and the risk of leaving expensive diagnostics active.

---

## 6. Use trace counters before and after reproduction

Trace points count hits while disabled, which helps determine whether the suspected path is reached at all:

```bash
logmectl -p 7791 trace stat '*WorkerLoop*'
logmectl -p 7791 trace enable '*WorkerLoop*'
# reproduce the problem
logmectl -p 7791 trace stat '*WorkerLoop*'
logmectl -p 7791 trace disable '*WorkerLoop*'
```

A zero hit count can disprove the suspected execution path without enabling broad debug logging.

---

## 7. Restore the normal state

Examples:

```bash
logmectl -p 7791 trace disable '*WorkerLoop*'
logmectl -p 7791 subsystem --remove-level DSL
logmectl -p 7791 subsystem --unblock noise
logmectl -p 7791 subsystem --clear-allowed
logmectl -p 7791 level --channel http info
logmectl -p 7791 channel --disable http
```

Restore only values that were temporary. Do not blindly clear all filters or levels when they may be part of the normal production configuration.

---

## 8. Use `logmeweb` for interactive investigation

`logmeweb` uses the same control server and provides views for:

- overview;
- channels;
- subsystems;
- trace points;
- logs;
- manual commands.

Use it when browsing and comparing state is more convenient than repeating command-line queries. Use `logmectl` for scripts, remote shell sessions, reproducible command logs, and automation.

See [logmeweb](Logmeweb).

---

## 9. Apply diagnostic commands at startup when the process cannot stay running

The application must explicitly opt in:

```cpp
#include <Logme/EnvironmentControl.h>
#include <Logme/Logme.h>

Logme::EnvironmentControlOptions options;
options.Policy = Logme::ControlPolicy::Safe();
options.ErrorMode = Logme::EnvironmentControlErrorMode::CONTINUE_ON_ERROR;

bool ok = Logme::Instance->ApplyEnvironmentControl(options);
```

Then start it with temporary commands:

```bash
LOGME_CONTROL="channel --enable http; level --channel http debug; trace enable *Startup*" ./app
```

This is useful for service managers, containers, CI, and startup-only failures. logme never reads `LOGME_CONTROL` unless the application calls `ApplyEnvironmentControl()`.

---

## 10. Restrict untrusted command sources

Use `ControlPolicy::Safe()` for sources that should change levels, flags, trace points, log statistics, and subsystem filters but must not create files or change routing.

Use `Diagnostic()` only when temporary backend changes are required. File backends remain disabled in the built-in diagnostic policy unless explicitly allowed in a custom policy.

Use `Full()` only for trusted administrative paths.

Control policy is checked per command and is not transactional.

---

## Security checklist

- Bind to loopback unless remote access is required.
- Use TLS and a password for remote control.
- Do not expose the control port directly to untrusted networks.
- Prefer restricted policies for environment variables, plugins, UIs, and custom endpoints.
- Avoid leaving Debug levels, trace points, or temporary backends active after the incident.
- Remember that log contents may include operational or sensitive details.

---

## Reference

- [Runtime Control](Runtime-Control)
- [Control Server](Control-Server)
- [logmectl](Logmectl)
- [logmeweb](Logmeweb)
- [Trace Points](Trace-Points)
- [Subsystem Level Overrides](Subsystem-Level-Overrides)
- [Environment Control](Environment-Control)
- [Control Policies](Control-Policies)
- [Security](Security)

## Further reading

- [Manage Diagnostics Without Restarting](https://tips.efmsoft.com/manage-diagnostics-without-restarting/)
- [Trace Points in C++: Diagnosing Production Systems Without Restart](https://tips.efmsoft.com/trace-points-in-cpp/)
