# Channels example

## Channels

This example shows how to work with multiple channels.

## What it demonstrates

- Creating named channels
- Making a channel visible with a backend
- Making a channel visible by linking it to `::CH`
- Logging with either `Logme::ID` or `ChannelPtr`

## Notes

- A custom channel does not produce visible output until it has backends or links.
- Passing `ChannelPtr` avoids channel name lookup.

## Console output

```text
2026-04-24 21:26:21:236   main(): Connected
2026-04-24 21:26:21:236 W main(): RTT=12 ms
2026-04-24 21:26:21:236   main(): Connected (ChannelPtr)
2026-04-24 21:26:21:236 W main(): RTT=12 ms (ChannelPtr)
2026-04-24 21:26:21:236   main(): Open file
2026-04-24 21:26:21:236 E Error: main(): Open failed: access denied
2026-04-24 21:26:21:236   main(): Button clicked
```

## Source code
### Sources

Repository folder: [examples/Channels](https://github.com/efmsoft/logme/tree/master/examples/Channels)

#### Channels.cpp

[Open in repository](https://github.com/efmsoft/logme/blob/master/examples/Channels/Channels.cpp)

```cpp
#include <Logme/Logme.h>

#include <Logme/Backend/ConsoleBackend.h>

#include <memory>

#if defined(_MSC_VER)
#pragma warning(disable: 4840)
#endif

int main()
{
  // NOTE:
  // You can log to any channel ID, but to actually see output you must:
  //   1) Create the channel (if it does not exist yet)
  //   2) Add one or more backends, OR link it to another channel that has backends
  //
  // The default channel (::CH) is created automatically. It prints to console and, on Windows,
  // also to the debugger output (OutputDebugStringA).

  Logme::ID net{"net"};
  Logme::ID fs{"fs"};
  Logme::ID ui{"ui"};

  // Option A: create a channel and attach a backend directly.
  auto netCh = Logme::Instance->CreateChannel(net);
  netCh->AddBackend(std::make_shared<Logme::ConsoleBackend>(netCh));

  // Option B: link a channel to the default channel.
  // A linked channel logs to its own backends first, then forwards to the linked channel.
  auto fsCh = Logme::Instance->CreateChannel(fs);
  fsCh->AddLink(::CH);

  auto uiCh = Logme::Instance->CreateChannel(ui);
  uiCh->AddLink(::CH);

  // You can pass Channel ID...
  LogmeI(net) << "Connected";
  LogmeW(net, "RTT=%d ms", 12);

  // ...or ChannelPtr (slightly faster, avoids name lookup).
  LogmeI(netCh) << "Connected (ChannelPtr)";
  LogmeW(netCh, "RTT=%d ms (ChannelPtr)", 12);

  LogmeI(fs) << "Open file";
  LogmeE(fs, "Open failed: %s", "access denied");

  LogmeI(ui) << "Button clicked";

  return 0;
}
```

---

Previous: [Basic](Examples-Basic) | Next: [ChannelSetup](Examples-ChannelSetup)

