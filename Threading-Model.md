# Threading Model

logme is designed to be thread-safe.

- Logging may occur from multiple threads
- Backends must handle concurrent calls
- Runtime reconfiguration is synchronized internally
