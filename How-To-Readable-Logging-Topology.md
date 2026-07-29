# How to Design a Readable Logging Topology

Readable logs come from deliberate separation of routing, classification, and temporary context.

In logme these responsibilities are different:

```text
channel       = where the record is routed and how the destination handles it
subsystem     = which functional area produced the record
thread context = which temporary request, connection, or worker context owns it
error channel = additional delivery path for Error and Critical records
```

Do not use all four mechanisms for the same job.

---

## 1. Start with destination policy

Create a channel when records need a distinct destination or policy:

- another file;
- another output format;
- another retention rule;
- an independently controllable level;
- a temporary backend added during diagnostics.

Typical stable channels might be:

```text
main
requests
audit
security
performance
```

Do not create a channel for every source file or class. That produces a large topology without improving operations.

---

## 2. Use subsystems for functional classification

Inside one destination, attach short subsystem names:

```cpp
void SendRequest()
{
  LOGME_SUBSYSTEM(SUBSID, "http");
  LogmeI("sending request");
}
```

Use names no longer than eight bytes because `Logme::SID` stores a compact eight-byte identifier.

Good examples:

```text
http tls db cache auth sync dsl
```

Subsystems let operators block, allow, or change the level for one functional area without changing channel routing.

---

## 3. Use links to aggregate channels

A source channel can write locally and then forward the same record to a linked channel:

```cpp
auto requests = Logme::Instance->CreateChannel(Logme::ID{"requests"});
requests->AddLink(::CH);
```

Links are routing, not inheritance. Every channel in the chain applies its own enabled state, level, output flags, backends, and formatting.

A useful model is:

```text
request-specific channel -> requests aggregate -> main operational output
```

Keep the chain short enough that an operator can predict where one record will appear.

---

## 4. Avoid duplicate delivery

This topology writes one record twice to equivalent console destinations:

```text
source channel
  + local ConsoleBackend
  + link to default channel with ConsoleBackend
```

Choose one of these patterns:

```text
source channel -> local backends only
```

or:

```text
source channel -> link to aggregate output
```

Use both only when the destinations intentionally differ.

For an exceptional message that must remain local, disable the link for that record with an override. See [Override Scopes](Override-Scopes).

---

## 5. Route lower-level code through the current request or worker

Code deep in a library often should not receive a channel argument through every function. Install the current channel in thread context:

```cpp
static void LibraryWork()
{
  LogmeI("library work started");
}

static void ProcessRequest()
{
  auto requestChannel = Logme::Instance->CreateChannel();
  requestChannel->AddLink(::CH);

  {
    LogmeThreadChannel(requestChannel->GetID());

    LogmeI(requestChannel, "request accepted");
    LibraryWork();
  }

  Logme::Instance->Autodelete(requestChannel->GetID());
}
```

The channel-less call in `LibraryWork()` uses the current thread channel. The nested scope restores the previous thread channel before `Autodelete()` removes the temporary channel after its backends become idle.

Use this pattern for worker threads and request processing where the work remains on the same thread. Do not assume a thread-local context automatically follows work moved to another executor thread; install the appropriate context there too. Do not create per-request channels without deleting them, because every generated channel is retained in the logger's channel map until `DeleteChannel()` or `Autodelete()` is called.

See [ThreadContext example](Examples-ThreadContext).

---

## 6. Add a central error stream only when it has operational value

Create a normal errors channel and backend:

```cpp
LOGME_CHANNEL(ErrorChannelId, "errors");

auto errors = Logme::Instance->CreateChannel(ErrorChannelId);

auto file = std::make_shared<Logme::FileBackend>(errors);
file->CreateLog("errors.log");
errors->AddBackend(file);

Logme::Instance->SetErrorChannel(ErrorChannelId);
```

The original channel still receives the error. The error channel receives an additional copy with link propagation disabled for that copy.

Use this for a compact operational failure stream. Do not turn it into another routing hub.

---

## 7. Give long-lived workers readable thread names

A numeric thread id is useful for correlation, but a stable worker name explains the thread's role. Associate the name with the channel used by that worker:

```cpp
static void NetworkWorker(const Logme::ChannelPtr& channel)
{
  LogmeThreadChannel(channel->GetID());
  LogmeThreadName(channel, "network-worker");

  LogmeI("worker started");
  RunNetworkLoop();
}
```

`LogmeThreadName` is an RAII scope. It restores the previous name when the scope ends. With the channel's `ThreadTransition` output flag enabled, logme emits thread-name transition records; enabling `ThreadID` on normal records keeps concurrent lines correlatable.

Set the name in every executor thread that performs the work. A name and thread-local channel context do not move automatically with a task transferred to another thread.

See [Multithread example](Examples-Multithread), [Thread Context example](Examples-ThreadContext), and [OutputFlags](OutputFlags).

---

## 8. Choose output fields that identify concurrent work

For multithreaded services, include enough fields to reconstruct interleaving:

```json
{
  "flags": {
    "service-text": {
      "timestamp": "local",
      "signature": true,
      "method": true,
      "threadid": true,
      "channel": true,
      "subsystem": true,
      "location": "short",
      "eol": true
    }
  }
}
```

Use channel and subsystem fields when operators actually filter or reason by them. Avoid adding every available field when it makes each line harder to scan.

---

## 9. Use stable message wording

Prefer a stable action plus the fields that explain it:

```cpp
LogmeI("request accepted: id=%llu, peer=%s", requestId, peer.c_str());
LogmeW("request timed out: id=%llu, elapsed=%u ms", requestId, elapsedMs);
```

Avoid chains of vague lines such as:

```text
start
processing
failed
```

A useful record should remain understandable when viewed outside the surrounding lines.

---

## 10. Put verbose sequences at Debug or behind trace points

A multi-line explanation of every successful operation rarely belongs at `Info` in production.

Use:

- `Info` for important lifecycle and business/operational events;
- `Warning` for degraded but continuing behavior;
- `Error` for failed operations that need attention;
- `Debug` for detailed execution steps;
- trace points for dormant diagnostics that should be enabled only during an incident.

See [Choosing Logging Macros](Choosing-Logging-Macros) and [Trace Points](Trace-Points).

---

## 11. Control repeated failures at the call site

A reconnect loop can make an otherwise good topology unreadable. Choose the repetition mechanism deliberately:

```cpp
LogmeW_Once("optional configuration is missing");
LogmeI_Every(1000, "worker is still waiting");
LogmeW_CollapseEvery(1000, "backend connection failed; retrying");
```

Use `CollapseIgnoreEvery` when volatile fields prevent identical formatted text:

```cpp
LogmeE_CollapseIgnoreEvery(
  "request=[0-9]+"
  , 1000
  , "request=%llu backend connection failed"
  , requestId
);
```

See [Collapse Logging](Collapse).

---

## Example topology

```text
                    +-> requests.log
request channel ----+
                    +-> main channel -> application.log

http/tls/auth        subsystem tags inside request records

Error/Critical ------> errors channel -> errors.log
```

This topology gives:

- per-request temporary context;
- one aggregate request stream;
- one main operational stream;
- independently filterable functional tags;
- one compact error stream.

It does not require a separate channel for every class or subsystem.

---

## Review checklist

Before accepting a topology, answer these questions:

1. Can an operator predict every destination for one record?
2. Does each channel correspond to a real destination or policy difference?
3. Are subsystems short, stable functional tags?
4. Can one noisy subsystem be disabled without changing routing?
5. Can a request or worker be followed across lower-level calls?
6. Are errors intentionally duplicated, rather than duplicated accidentally?
7. Are verbose sequences kept out of normal `Info` output?
8. Are repeated failures rate-limited or collapsed at the source?

---

## Reference

- [Core Concepts](Core-Concepts)
- [Routing](Routing)
- [Channel Links](Channel-Hierarchy)
- [Subsystems](Subsystems)
- [Subsystem Level Overrides](Subsystem-Level-Overrides)
- [Error Channel](Error-Channel)
- [Output Format](Output-Format)
- [ThreadContext example](Examples-ThreadContext)

## Further reading

- [Readable logs in C++: practical techniques with logme](https://tips.efmsoft.com/readable-logs-in-c-practical-techniques-with-logme/)
- [logme Channels: Routing, Links, and Runtime Control](https://tips.efmsoft.com/logme-channels-routing-links-runtime-control/)
- [Logging channels in C++: spdlog vs logme](https://tips.efmsoft.com/channels-in-c-logging-libraries-spdlog-vs-logme/)
- [Logging Subsystems in C++: Why They Matter and How to Use Them](https://tips.efmsoft.com/logging-subsystems-in-c-why-they-matter-and-how-to-use-them/)
