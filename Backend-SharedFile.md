# SharedFileBackend

`SharedFileBackend` is a file backend for cases where the log file is not owned continuously by one backend instance. It is deliberately different from `FileBackend`: it does not keep a queue and it does not register with the file manager for asynchronous batching.

## Write path

When a record arrives, `Display()` takes the backend lock and calls `CreateLog()`. The current implementation then performs the whole write operation for that record:

- processes the configured file-name template with `ProcessTemplate()`
- resolves relative paths against the logger home directory
- creates missing parent directories
- opens the file in append mode using the configured timeout
- truncates the file to `max-size`
- formats the record using the owner channel flags
- writes the bytes
- closes the file

That open/write/close pattern is the key difference from `FileBackend`.

See [Utility Helpers](Utility-Helpers#path-and-file-name-templates) for the placeholders accepted by `ProcessTemplate()`.

## When it is useful

The backend is useful when several processes may need to append to the same physical log file, or when keeping the file open permanently is undesirable. It gives up some throughput in exchange for that access pattern.

If one process owns the log stream and performance matters, `FileBackend` is normally the better choice because it batches data through its internal queue and file-manager thread.

## Configuration

The supported configuration keys are `file`, `max-size`, and `timeout`. The `file` key is required.

`max-size` limits the resulting file size through truncation logic; it should not be confused with daily rotation in `FileBackend`. `timeout` controls how long the backend is willing to wait while opening the file.

`max-size` accepts the common byte-size syntax (`64Mb`, `1Gb`, or a plain byte count). `timeout` accepts the common interval syntax (`100ms`, `30s`, `5min`, or a plain millisecond count). See [Utility Helpers](Utility-Helpers) for the parser details.

Implementation note: the current parser passes `MaxSize` as the fallback value when converting a present but invalid string `timeout`. Valid timeout strings are parsed normally, and a missing `timeout` keeps the constructor default.

## What it does not do

`SharedFileBackend` does not provide the advanced file pipeline from `FileBackend`. In particular, it does not have daily rotation, async flush scheduling, queue pressure handling, shutdown draining through the file manager, or the same detailed write counters.

Its value is simple shared-file append behavior, not high-throughput logging.
