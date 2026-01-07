# Routing

Routing defines how log messages move between channels and backends.

## Message Flow

1. A message is emitted to a channel
2. Routing rules determine propagation
3. Backends receive the message

## Characteristics

- Routing is explicit
- Cycles are prevented
- Duplicate backend delivery is avoided
