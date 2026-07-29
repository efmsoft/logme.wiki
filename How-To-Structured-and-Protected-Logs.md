# How to Produce Structured and Protected Logs

This runbook separates four different requirements that are often confused:

1. emit JSON or XML records at runtime;
2. convert an existing log into a finalized document;
3. make file records unreadable to casual inspection;
4. hide selected string literals from plain-text binary inspection.

These mechanisms solve different problems and should not be described as interchangeable security controls.

---

## 1. Emit JSON records without changing logging calls

Change the channel output format while keeping normal calls:

```cpp
Logme::OutputFlags flags =
  Logme::Instance->GetDefaultChannelPtr()->GetFlags();

flags.Format = Logme::OUTPUT_JSON;
flags.Channel = true;
flags.Method = true;

Logme::Instance->GetDefaultChannelPtr()->SetFlags(flags);
LogmeI("server started");
```

The result is one JSON object per accepted record. Runtime output is JSONL-style, not one global JSON array.

Use `OUTPUT_XML` for independent XML `<event>` records.

See [Structured Logging](Structured-Logging) and [Structured Output example](Examples-StructuredOutput).

---

## 2. Add request or tenant fields to structured output

Use scoped thread fields for one operation:

```cpp
Logme::ThreadFields fields;
fields.Set("request_id", "request-42");
fields.Set("tenant", "demo");

{
  LogmeThreadFields(fields);
  LogmeI("request accepted");
}
```

Use `SetThreadField()` for longer-lived thread state and clear it when the thread changes role:

```cpp
Logme::Instance->SetThreadField("request_id", "request-43");
LogmeI("request started");
Logme::Instance->ClearThreadFields();
```

Thread fields are emitted by structured formats. Normal text output ignores them.

---

## 3. Customize structured field names

Change names globally when a collector expects a fixed schema:

```cpp
Logme::SetOutputFieldName(Logme::OUTPUT_FIELD_MESSAGE, "msg");
Logme::SetOutputFieldName(Logme::OUTPUT_FIELD_LEVEL, "lvl");
```

Restore defaults when the custom schema is no longer needed:

```cpp
Logme::ResetOutputFieldNames();
```

The same names can be configured through the top-level `structured_fields` JSON object.

See [JSON Configuration](Configuration-JSON).

---

## 4. Choose runtime streaming versus a finalized document

Runtime structured logging intentionally writes independent records. This is appropriate for collectors, pipes, agents, and tailing consumers.

When another tool requires a complete JSON array or one XML root element, post-process the file:

```bash
logmefmt --input text --output json --in app.log --out app.json --finalize
logmefmt --input text --output xml --in app.log --out app.xml --finalize
```

For an existing JSONL stream:

```bash
logmefmt --input json --output json --in app.jsonl --out app.json --finalize
```

See [logmefmt](Logmefmt).

---

## 5. Obfuscate file records during normal operation

Generate a 32-byte key:

```bash
logmeobf --generate-key --key-out logme.key
```

Load the key into an `ObfKey` and install it before file records are written:

```cpp
ObfKey key{};
// Fill all bytes of key from the application's key source.
Logme::Instance->SetObfuscationKey(&key);
```

When a key is installed, `FileBackend` writes binary obfuscated records rather than readable text. The key is copied by the logger.

Key loading and storage are application responsibilities. Do not ship the key next to the log when the goal is to restrict access.

See [Log Obfuscation](Log-Encryption) and [logmeobf](Logmeobf).

---

## 6. Deobfuscate a selected file for analysis

```bash
logmeobf \
  --deobfuscate \
  --key-file logme.key \
  --in app.logobf \
  --out app.log
```

The tool can also obfuscate an existing readable log:

```bash
logmeobf \
  --obfuscate \
  --key-file logme.key \
  --in app.log \
  --out app.logobf
```

JSON and XML are treated as one record per line. Text input is grouped by normal logme record prefixes so embedded message lines remain with their record.

---

## 7. Understand the protection boundary

File obfuscation helps against:

- casual opening in a text editor;
- accidental disclosure of readable records;
- routine copying of logs into places where raw text should not appear.

It does not provide:

- authenticated encryption;
- access control;
- tamper detection;
- protection from a user who can inspect process memory or recover an embedded key;
- compliance-grade key management.

Use OS permissions, storage encryption, secret management, transport security, and application data-minimization rules for those requirements.

See [Security](Security).

---

## 8. Obfuscate selected format strings in the executable

Use `OBF(...)` for a string literal that should not appear as plain text in the binary:

```cpp
LogmeI(OBF("authentication failed for user=%s"), user.c_str());
```

A custom compile-time key can be selected before including logme headers:

```cpp
#define LOGME_OBFSTR_KEY 0x12345678u
#include <Logme/Logme.h>
```

This is separate from file-record obfuscation:

- `OBF(...)` affects a selected literal in the executable;
- `SetObfuscationKey()` affects formatted records written by `FileBackend`.

Neither mechanism replaces secure secret handling. Sensitive values should not be logged merely because the format string is hidden.

---

## 9. Minimize sensitive data before choosing a format

Structured logs make fields easier to query, but they also make sensitive values easier to extract at scale. Establish rules for:

- passwords and authentication codes;
- access and refresh tokens;
- cookies and authorization headers;
- request/response bodies;
- personal identifiers;
- filesystem paths and internal topology;
- cryptographic material.

Prefer omission or redaction before file protection. Obfuscating a record does not make unnecessary sensitive logging a good design.

---

## 10. Practical selection table

| Requirement | Mechanism |
|---|---|
| Collector reads events as they arrive | runtime JSON/XML output |
| Analyst needs one complete document | `logmefmt --finalize` |
| Log file should not be casually readable | FileBackend record obfuscation |
| Existing readable log must be converted | `logmeobf --obfuscate` |
| Selected literal should not be plain text in executable | `OBF(...)` |
| Strong confidentiality and integrity | external security controls, not logme obfuscation alone |

---

## Reference

- [Structured Logging](Structured-Logging)
- [OutputFlags](OutputFlags)
- [Structured Output example](Examples-StructuredOutput)
- [logmefmt](Logmefmt)
- [Log Obfuscation](Log-Encryption)
- [logmeobf](Logmeobf)
- [Security](Security)


## Further reading

- [logmefmt: зачем нужен post-processing логов](https://tips.efmsoft.com/ru/logmefmt-post-processing-logs/)
