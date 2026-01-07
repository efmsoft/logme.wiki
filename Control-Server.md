# Control Server

logme can optionally run a built-in control server that allows runtime inspection
and management of the logging system.

## Overview

When enabled, the control server listens on a configured TCP port and accepts
management commands.

The control server allows:
- Listing existing channels
- Inspecting channel configuration
- Enabling or disabling channels and backends
- Runtime reconfiguration without restarting the application

## Supported Commands

Typical commands include:
- `list` — list all channels
- `channel <name>` — show detailed channel information

The exact command set depends on the build configuration.

## Security Considerations

The control server is intended for trusted environments.
It should not be exposed to untrusted networks.
