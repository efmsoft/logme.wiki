# How to Investigate Logging Performance

Use this runbook after a system profiler shows logging code, file writes, queue processing, or console output consuming significant time.

A system profiler answers:

```text
which functions or threads are expensive?
```

The logme `logstat` profiler answers:

```text
which logging call sites, channels, routes, backends, and files created that work?
```

`logstat` is disabled by default and is intended to be enabled only for a representative diagnostic interval.

---

## 1. Confirm the external symptom

Start with an operating-system profiler or runtime metrics. Typical signals are:

- `FileBackend` or file worker code near the top of a CPU profile;
- frequent `write`, `writev`, or equivalent system calls;
- a busy logging thread;
- high disk throughput;
- growing logging queues;
- dropped records;
- unexpectedly large log directories.

Do not assume asynchronous logging itself is the cause. The application may simply be producing too many records, too many bytes, or too much fan-out.

---

## 2. Measure idle behavior first

```bash
logmectl -p 7791 logstat start
sleep 60
logmectl -p 7791 logstat stop
```

Save these reports:

```bash
logmectl -p 7791 logstat backends --sort bytes --limit 20
logmectl -p 7791 logstat outputs --backend FileBackend --sort bytes --limit 50
logmectl -p 7791 logstat outputs --backend FileBackend --sort records --limit 50
logmectl -p 7791 logstat files --sort batches --limit 20
```

Idle output often reveals reconnect loops, polling diagnostics, health messages, or repeated errors that should not run continuously.

---

## 3. Repeat under representative load

Reset or start a new generation, run normal traffic for a defined interval, and collect the same reports.

```bash
logmectl -p 7791 logstat reset
logmectl -p 7791 logstat start
# run representative traffic
logmectl -p 7791 logstat stop
```

Compare idle and load results. A statement that dominates only under real load may be legitimate but too verbose; a statement that dominates at idle is usually a stronger design smell.

---

## 4. Find high-volume source sites

Sort by bytes:

```bash
logmectl -p 7791 logstat top --sort bytes --limit 50
```

This finds source calls with large rendered message bodies before destination fan-out.

Sort by records:

```bash
logmectl -p 7791 logstat top --sort records --limit 50
```

This finds high-frequency calls that may dominate formatting, locking, queueing, and wakeups even when each record is small.

Review adjacent rows with the same counts. They often form one verbose sequence emitted for every operation.

---

## 5. Include routing and final backend size

Use `outputs` when links, destination flags, or multiple backends can multiply the work:

```bash
logmectl -p 7791 logstat outputs \
  --backend FileBackend \
  --sort bytes \
  --limit 50
```

Then sort by records:

```bash
logmectl -p 7791 logstat outputs \
  --backend FileBackend \
  --sort records \
  --limit 50
```

`output-bytes` reflects the final destination record size and routing fan-out. This is the report to use when one source record may reach several channels or backends.

---

## 6. Identify the dominant destination

```bash
logmectl -p 7791 logstat backends --sort bytes --limit 30
logmectl -p 7791 logstat backends --sort records --limit 30
```

This separates problems such as:

- one file channel receiving most output;
- console output becoming the bottleneck;
- a routing chain multiplying records;
- a diagnostic backend left enabled.

Inspect [Routing](Routing) when the same source site appears in several destination rows.

---

## 7. Inspect FileBackend queue and worker behavior

```bash
logmectl -p 7791 logstat files --sort written-bytes --limit 30
logmectl -p 7791 logstat files --sort batches --limit 30
logmectl -p 7791 logstat files --sort dropped-bytes --limit 30
logmectl -p 7791 logstat files --sort errors --limit 30
```

Interpret the results as follows.

### Accepted bytes closely match written bytes

The worker is keeping up. The dominant cost is probably record production, formatting, routing, or normal disk output. Fix the hot source sites before changing queue policy.

### Many records and small batches

The worker wakes frequently. First inspect `outputs --sort records`; one or several noisy call sites may be fragmenting the workload.

### Accepted bytes remain above written bytes

Some data may still be queued. Flush logs before stopping the interval when exact drain comparison matters:

```cpp
Logme::Instance->FlushAll();
```

A persistent difference can also indicate write failures.

### Queue-dropped records or bytes are non-zero

The queue could not accept all output and records were lost. Investigate immediately. Reduce accidental logging volume and verify queue capacity and worker progress.

### Write errors are non-zero

Check permissions, free space, filesystem availability, rotation, archive directories, and compression/retention paths. Lowering log volume does not repair an I/O failure.

---

## 8. Choose the correction by cause

### A few call sites dominate records

Possible corrections:

- move detailed success-path messages from `Info` to `Debug`;
- combine a verbose multi-line trace into one useful record;
- use `_Every` for periodic state;
- use `_CollapseEvery` for repeated errors;
- use trace points for dormant diagnostics.

### A few call sites dominate bytes

Possible corrections:

- shorten repeated payload dumps;
- avoid logging full documents or buffers on every success;
- put large diagnostics behind `_Do` and Debug/trace control;
- log identifiers and sizes normally, full data only on demand.

### Routing multiplies output

Remove unintended local backends or links, or redesign the aggregation path. Links are delivery, not inheritance.

### Console is dominant

Console output is often much slower than file buffering. Disable unnecessary production console output or reduce its level.

### File writes fail

Fix the storage problem first. Do not hide the signal by disabling the affected records.

---

## 9. Re-measure after each meaningful change

Run the same workload and reports again. Compare:

- total records;
- total bytes;
- top source sites;
- top destination routes;
- file batches;
- queue drops;
- write errors;
- external CPU and disk profile.

A good change reduces the responsible metric without removing diagnostics needed to understand failures.

---

## 10. Keep the profiler off normally

When collection is disabled, the source-site path is deliberately minimal: no registration, counters, locks, allocations, time queries, maps, or source metadata copying. Enable it only when attribution is needed and stop it after the representative interval.

---

## Reference

- [Log Source Profiling](Log-Source-Profiling)
- [Log statistics profiling example](Examples-LogStatisticsProfiling)
- [Performance](Performance)
- [Why logme is fast](Why-logme-is-fast)
- [Choosing Logging Macros](Choosing-Logging-Macros)
- [Collapse Logging](Collapse)
- [Routing](Routing)
- [File Backend](Backend-File)

## Further reading

- [Log Source Profiling: Which Log Statement Is Responsible?](https://tips.efmsoft.com/find-log-statements-causing-performance-problems/amp/)
- [Async Logging Is Not a Silver Bullet — What Actually Limits Performance](https://tips.efmsoft.com/async-logging-is-not-a-silver-bullet/)
- [What Does LOG_INFO() Really Cost? A Benchmark of C++ Logging Libraries](https://tips.efmsoft.com/cpp-logging-performance-benchmark/)
