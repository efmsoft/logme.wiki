# Configuration

logme supports both programmatic setup and JSON-based setup.
The JSON loader is not a thin wrapper around a few options: it can rebuild the
channel graph, apply backend-specific settings, restore subsystem policy,
configure the home-directory watchdog, and start the control server.

This page is an overview. The exact JSON fields are documented in
[[Configuration-JSON|Configuration-JSON]].

## What can be configured

The current implementation can configure:

- the home directory used to resolve relative file paths
- the optional directory-size watchdog for log files
- named `OutputFlags` presets
- structured output field names
- channels (name, level, enabled state, flags, link)
- attached backends and backend-specific parameters
- subsystem reporting policy
- the built-in control server

A few important details:

- channel configuration is **replacement-oriented**: loading configuration
  rebuilds the configured channels and replaces the live channel map
- JSON configuration and runtime control are related but not identical: the
  control server exposes only a subset of the full JSON language
- runtime backend creation through the control server uses backend defaults; it
  does not allow specifying file names, buffer sizes, rotation policy, etc.

## Default channel

If no explicit configuration is loaded, logme creates a default channel with:

- default `OutputFlags`
- filter level `DEFAULT_LEVEL` (`info`)
- `ConsoleBackend`
- `DebugBackend` in debug builds

In JSON, the default channel is represented by an empty channel name (`""`).
If it is omitted from the configuration, logme recreates it after channel
replacement.

## Loading configuration

`Logger::LoadConfiguration()` parses JSON, optionally extracts a subsection,
and then applies the sections in this order:

1. control settings
2. flag presets
3. channel definitions
4. subsystem policy
5. home-directory settings
6. channel creation / replacement
7. control-server startup

If any mandatory parse step fails, the call returns `false`.

## Error handling

Configuration loading is deliberately conservative:

- wrong field types usually fail the load
- unsupported optional flag names may only produce warnings in some cases
- backend creation failure causes overall configuration failure

The loader functions can optionally return a human-readable error string:

```cpp
std::string error;
if (!Logme::Instance->LoadConfiguration(jsonText, nullptr, &error))
{
  std::cerr << "logme configuration failed: " << error << std::endl;
}

if (!Logme::Instance->LoadConfigurationFile("logme.json", nullptr, &error))
{
  std::cerr << "logme configuration file failed: " << error << std::endl;
}
```

The `error` pointer is optional. When it is supplied, the string is cleared at the
beginning of the call and filled when the function can report a concrete reason
for returning `false`. This is useful for applications that want to print or log
the exact startup configuration problem instead of only knowing that loading
failed.

For precise field names and types, see [[Configuration-JSON|Configuration-JSON]].
