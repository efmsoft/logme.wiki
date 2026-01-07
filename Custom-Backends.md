# Custom Backends

logme allows users to implement custom backends.

## Overview

A custom backend can be used to:
- Capture log output for testing
- Forward logs to external systems
- Implement application-specific storage

## Integration

Custom backends:
- Implement the backend interface
- Can be attached to any channel
- Participate in normal routing

## Example

A reference implementation of a custom backend is provided in the test suite
(TestBackend).

This backend is used to validate routing, filtering, and message delivery
behavior in automated tests.
