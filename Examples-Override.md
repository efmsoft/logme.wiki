# Override example

## Override

This example shows how local overrides modify a log record.

## What it demonstrates

- Creating a `Logme::Override`
- Removing the method name from output
- Using overrides with the default channel and a custom channel
- Stream-style and printf-style calls with the same override

## Notes

- Overrides can be applied per call without changing global logger configuration.

## Console output

```text
2026-04-24 21:26:29:360   DefaultBehavior(): Default output
2026-04-24 21:26:29:360   Method removed (stream)
2026-04-24 21:26:29:360   Method removed (printf): 7
2026-04-24 21:26:29:360 W Warning with override
2026-04-24 21:26:29:360 E Error: Error with override: fail
```

## Source code
### Sources

Repository folder: [examples/Override](https://github.com/efmsoft/logme/tree/master/examples/Override)

#### Override.cpp

[Open in repository](https://github.com/efmsoft/logme/blob/master/examples/Override/Override.cpp)

```cpp
#include <Logme/Logme.h>

static void DefaultBehavior()
{
  LogmeI() << "Default output";
}

static void WithoutMethod()
{
  Logme::Override ovr;
  ovr.Remove.Method = true;

  LogmeI(ovr) << "Method removed (stream)";
  LogmeI(ovr, "Method removed (printf): %d", 7);
}

static void WithChannelAndOverride()
{
  Logme::ID ch{"custom"};

  auto channel = Logme::Instance->CreateChannel(ch);
  channel->AddLink(::CH);

  Logme::Override ovr;
  ovr.Remove.Method = true;

  LogmeW(ch, ovr) << "Warning with override";
  LogmeE(ch, ovr, "Error with override: %s", "fail");
}

int main()
{
  DefaultBehavior();
  WithoutMethod();
  WithChannelAndOverride();
  return 0;
}
```

---

Previous: [OneTime](Examples-OneTime) | Next: [Precheck](Examples-Precheck)

