# Architecture

logme is built around a flexible, runtime-configurable logging architecture.

The system is composed of channels, backends, and routing rules that form
a directed graph. This graph can be created statically, loaded from JSON,
or modified at runtime.

Key properties:
- Channels form a hierarchy
- Backends are attached to channels
- Messages propagate according to routing rules
- Configuration can be changed without recompilation
