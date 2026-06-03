# TypicalUsage examples

This directory shows the three common ways to use logme in an application. The examples are intentionally separate because these scenarios should not be mixed in one startup path.

## 1. Out-of-box usage

`OutOfBox.cpp` uses logme without explicit configuration. It writes to the default channel and is suitable for small tools, quick diagnostics, and first integration tests.

```cpp
LogmeI("application started with default logme configuration");
LogmeW("request %d took longer than expected", requestId);
```

Run:

```bash
./TypicalUsageOutOfBox
```

## 2. Code configuration

`CodeConfiguration.cpp` configures logging from C++ code. It creates an application channel, attaches console and file backends, sets the filter level, and then logs through that channel.

Use this style when the logging topology is part of the application logic or when the application does not use JSON configuration.

Run:

```bash
./TypicalUsageCodeConfiguration
```

## 3. Configuration file

`ConfigFile.cpp` loads logging setup from `typical-usage.json` or from a path passed on the command line. It does not create channels or backends in code after loading the file.

Use this style for production applications where channels, backends, levels, and runtime behavior should be adjustable without recompiling the application.

Run:

```bash
./TypicalUsageConfigFile typical-usage.json
```

Loading a JSON configuration file requires logme to be built with JsonCpp support.

## Build

```bash
cmake -S . -B build -DLOGME_BUILD_EXAMPLES=ON
cmake --build build
```

The binaries are placed in the examples output directory used by the main build.

## Console output

```text
$ TypicalUsageOutOfBox
2026-06-03 16:33:15:398   main(): application started with default logme configuration
2026-06-03 16:33:15:398   ProcessRequest(): request 1001 accepted
2026-06-03 16:33:15:398 W ProcessRequest(): request 1001 took longer than expected
2026-06-03 16:33:15:398 E Error: main(): example error record

$ TypicalUsageCodeConfiguration
2026-06-03 16:33:15:508   main(): application started with code configuration
2026-06-03 16:33:15:508   ProcessRequest(): request 1001 accepted
2026-06-03 16:33:15:508 D ProcessRequest(): request 1001 loaded cached profile
2026-06-03 16:33:15:508 W ProcessRequest(): request 1001 took longer than expected
2026-06-03 16:33:15:508 E Error: main(): example error record

$ TypicalUsageConfigFile
2026-06-03 16:33:15:603   main(): application started with embedded configuration
2026-06-03 16:33:15:603   ProcessRequest(): request 1001 accepted
2026-06-03 16:33:15:603 W ProcessRequest(): request 1001 took longer than expected
2026-06-03 16:33:15:603 E Error: main(): example error record
```

## Source code
### Sources

Repository folder: [examples/TypicalUsage](https://github.com/efmsoft/logme/tree/master/examples/TypicalUsage)

Files:
- [CodeConfiguration.cpp](https://github.com/efmsoft/logme/blob/master/examples/TypicalUsage/CodeConfiguration.cpp)
- [ConfigFile.cpp](https://github.com/efmsoft/logme/blob/master/examples/TypicalUsage/ConfigFile.cpp)
- [OutOfBox.cpp](https://github.com/efmsoft/logme/blob/master/examples/TypicalUsage/OutOfBox.cpp)

#### CodeConfiguration.cpp

[Open in repository](https://github.com/efmsoft/logme/blob/master/examples/TypicalUsage/CodeConfiguration.cpp)

```cpp
#include <memory>

#include <Logme/Backend/ConsoleBackend.h>
#include <Logme/Backend/FileBackend.h>
#include <Logme/Logme.h>

static Logme::ChannelPtr CreateApplicationChannel()
{
  Logme::ID id{"app"};

  auto ch = Logme::Instance->CreateChannel(id, Logme::OutputFlags(), Logme::LEVEL_DEBUG);

  auto console = std::make_shared<Logme::ConsoleBackend>(ch);
  console->SetAsync(true);
  ch->AddBackend(console);

  auto file = std::make_shared<Logme::FileBackend>(ch);
  file->SetAppend(true);
  file->SetMaxSize(1024ULL * 1024);
  
  if (file->CreateLog("typical-usage.log") == false)
  {
    LogmeE("cannot create log file 'typical-usage.log'");
    exit(1);
  }

  ch->AddBackend(file);

  return ch;
}

static void ProcessRequest(
  const Logme::ChannelPtr& ch
  , int requestId
)
{
  Logme::SID network = Logme::SID::Build("network");
  Logme::SID storage = Logme::SID::Build("storage");

  LogmeI(ch, network, "request %d accepted", requestId);
  LogmeD(ch, storage, "request %d loaded cached profile", requestId);
  LogmeW(ch, network, "request %d took longer than expected", requestId);
}

int main()
{
  auto app = CreateApplicationChannel();

  LogmeI(app, "application started with code configuration");

  ProcessRequest(app, 1001);
  LogmeE(app, "example error record");

  return 0;
}
```

#### ConfigFile.cpp

[Open in repository](https://github.com/efmsoft/logme/blob/master/examples/TypicalUsage/ConfigFile.cpp)

```cpp
#include <string>

#include <Logme/Logme.h>

static const char* TYPICAL_USAGE_CONFIGURATION = R"json(
{
  "channels": [
    {
      "name": "",
      "level": "debug",
      "backends": [
        {
          "type": "ConsoleBackend",
          "async": false
        },
        {
          "type": "FileBackend",
          "append": true,
          "max-size": "1Mb",
          "file": "typical-usage-config.log"
        }
      ]
    }
  ]
}
)json";

static bool LoadLogmeConfiguration()
{
  std::string error;
  if (Logme::Instance->LoadConfiguration(TYPICAL_USAGE_CONFIGURATION, std::string(), &error))
  {
    return true;
  }

  LogmeE("cannot load logme configuration: %s", error.c_str());
  return false;
}

static void ProcessRequest(int requestId)
{
  LogmeI("request %d accepted", requestId);
  LogmeW("request %d took longer than expected", requestId);
}

int main()
{
  if (!LoadLogmeConfiguration())
  {
    return 1;
  }

  LogmeI("application started with embedded configuration");

  ProcessRequest(1001);
  LogmeE("example error record");

  return 0;
}
```

#### OutOfBox.cpp

[Open in repository](https://github.com/efmsoft/logme/blob/master/examples/TypicalUsage/OutOfBox.cpp)

```cpp
#include <Logme/Logme.h>

static void ProcessRequest(int requestId)
{
  LogmeI("request %d accepted", requestId);
  LogmeW("request %d took longer than expected", requestId);
}

int main()
{
  LogmeI("application started with default logme configuration");

  ProcessRequest(1001);
  LogmeE("example error record");

  return 0;
}
```

---

Previous: [TracePoints](Examples-TracePoints) | Next: [WindowsEventLogBackend](Examples-WindowsEventLogBackend)

