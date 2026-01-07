# Message Filtering and Callbacks

logme supports fine-grained control over message emission.

## Release Logging

By default, logging may be disabled in Release builds.
This behavior can be overridden at build time.

When enabled, each log message is passed through a user-provided callback
before it is emitted.

## Callback Behavior

The callback may:
- Allow or deny the message
- Implement dynamic muting
- Block messages from specific threads
- Apply custom runtime policies

If the callback denies a message, it is discarded before any backend processing.

## Performance

When logging is disabled, callback overhead is eliminated.
