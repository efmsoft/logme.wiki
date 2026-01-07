# Getting Started

logme can be used immediately without any configuration, or gradually extended
to a fully dynamic setup.

This page describes the three main usage models.

## 1. Default Setup (No Configuration)

If the application does not configure logme explicitly, a **default channel**
is created automatically.

Default behavior:
- A default channel exists
- Console output is enabled
- Debugger output is enabled on Windows **(only in Debug builds)**
- Reasonable formatting and severity filtering is applied

This setup is often sufficient for:
- Small tools
- Utilities
- Early development stages

## 2. Hardcoded Setup (Programmatic Configuration)

In this model, channels and backends are created explicitly in code.

Typical use cases:
- Highly constrained environments
- Applications with fixed logging topology
- Custom backend logic

### Example

```cpp
#include <Logme/logme.h>
#include <Logme/Backend/ConsoleBackend.h>

int main()
{
  auto root = Logme::Instance->CreateChannel("root");
  root->AddBackend(std::make_shared<ConsoleBackend>(root));

  auto http = Logme::Instance->CreateChannel("http");
  http->AddLink(root);

  // Goes to http backends (if any), then to root
  fLogmeI(http, "GET {} -> {}", "/index.html", 200);
  return 0;
}
```

## 3. JSON-based Setup

In this model, the entire logging topology is described in a JSON configuration file.

Advantages:
- No recompilation required
- Runtime reconfiguration
- Suitable for production systems

JSON configuration can be reloaded dynamically.

### Example configuration (`config.json`)

```json
{
  "channels": [
    {
      "name": "",
      "level": "info",
      "backends": [
        { "type": "ConsoleBackend" },
        {
          "type": "DebugBackend",
          "platform": "windows",
          "build": "debug"
        },
        {
          "type": "FileBackend",
          "file": "log.txt",
          "append": true
        }
      ]
    },
    {
      "name": "http",
      "link": ""
    }
  ]
}
```