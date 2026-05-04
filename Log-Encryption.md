# Log Obfuscation

logme has optional per-record obfuscation for file logs. Its purpose is to remove readable text from casual view. It should not be presented as a complete security system or as protection against a serious attacker who can analyze the binary, inspect process memory, or obtain the key.

## Why it exists

Logs often contain URLs, tokens, headers, user data, request bodies, or other strings that should not be lying around as plain text. Sometimes the practical requirement is not “make this impossible to decrypt”, but “do not let anyone open the log in a text editor and immediately read everything”.

That is the intended use case for logme obfuscation.

## Record format and algorithm

The implementation is in `Obfuscate.cpp` and `Obfuscate.h`. A key is 32 bytes (`LOGOBF_KEY_BYTES`), and each record uses a 12-byte nonce (`LOGOBF_NONCE_BYTES`).

Each obfuscated record starts with a small header containing a signature, the plaintext length, and the nonce. The payload is produced with a ChaCha20-style stream cipher function: generated keystream bytes are XORed with the formatted log text. `ObfDecryptRecord()` performs the same operation in reverse after checking the signature and length.

This is record-oriented obfuscation, not whole-file encryption. A damaged record does not necessarily make the entire file unreadable, and tools can process records one by one.

## Where it is applied

`FileBackend` applies obfuscation only when the logger has an obfuscation key. In `AppendObfuscated()`, the backend asks the owner logger for `GetObfuscationKey()`.

If no key is configured, the backend appends plain text. If a key exists, the already formatted log record is converted into an obfuscated binary record, and that binary data is queued or written instead of the original text.

This also means that an obfuscated log file is not a normal text log while obfuscation is enabled.

## Security expectations

The threat model is deliberately modest. Obfuscation helps against casual inspection, accidental disclosure, and situations where logs are copied into tickets or shared with people who should not see raw data.

It is not compliance-grade encryption, not access control, and not protection against a determined reverse-engineering effort. Key handling remains the responsibility of the application. If the key is embedded into the program or shipped next to the logs, the protection level is obviously lower than if the key is managed separately.

## Tools

The `logmeobf` tool can generate keys and convert logs. It exists for the practical workflow around obfuscated file logs: write unreadable records during normal operation, then deobfuscate them later when analysis is needed and the key is available.
