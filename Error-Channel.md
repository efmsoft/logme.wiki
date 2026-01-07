# Error Channel

logme supports designating a channel as the Error Channel.

## Purpose

The Error Channel receives:
- All Error level messages
- All Critical Error level messages

## Behavior

- Error messages are routed to the Error Channel
- Normal routing may continue in parallel
- The Error Channel is typically backed by a dedicated file or sink
