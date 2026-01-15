# JSON Configuration Format

This page describes the structure of the JSON configuration file supported by **logme**.

## Top-level sections

A JSON configuration may contain the following sections:

- `control`
- `home-directory`
- `flags`
- `channels`
- `subsystems`

---

## flags

(see previous sections for narrative description)

### JSON Schema (flags)

```json
{
  "type": "object",
  "additionalProperties": {
    "type": "object",
    "properties": {
      "Inherit": { "type": "string" },

      "Timestamp": { "type": ["string", "integer"] },
      "Signature": { "type": "boolean" },
      "Location":  { "type": ["string", "integer"] },
      "Method":    { "type": "boolean" },
      "Eol":       { "type": "boolean" },
      "ErrorPrefix": { "type": "boolean" },
      "Duration":  { "type": "boolean" },
      "ThreadID":  { "type": "boolean" },
      "ProcessID": { "type": "boolean" },
      "Channel":   { "type": "boolean" },
      "Highlight": { "type": "boolean" },
      "Console":   { "type": ["string", "integer"] },
      "DisableLink": { "type": "boolean" },
      "ThreadTransition": { "type": "boolean" },
      "Subsystem": { "type": "boolean" }
    },
    "additionalProperties": false
  }
}
```

---

## Full JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "properties": {
    "home-directory": {
      "type": "object",
      "required": ["path", "watch-dog"],
      "properties": {
        "path": { "type": "string" },
        "watch-dog": {
          "type": "object",
          "required": ["enable", "max-size", "check-periodicity", "file-extension"],
          "properties": {
            "enable": { "type": "boolean" },
            "max-size": { "type": "string" },
            "check-periodicity": { "type": "string" },
            "file-extension": {
              "type": "array",
              "items": { "type": "string" }
            }
          },
          "additionalProperties": false
        }
      },
      "additionalProperties": false
    },

    "control": {
      "type": "object",
      "required": ["interface", "port", "enable"],
      "properties": {
        "interface": { "type": "string" },
        "port": { "type": "integer" },
        "enable": { "type": "boolean" },
        "cert": { "type": "string" },
        "key": { "type": "string" },
        "pass": { "type": "string" }
      },
      "additionalProperties": false
    },

    "subsystems": {
      "type": "object",
      "required": ["block-listed", "list"],
      "properties": {
        "block-listed": { "type": "boolean" },
        "list": {
          "type": "array",
          "items": { "type": "string" }
        }
      },
      "additionalProperties": false
    },

    "flags": {
      "$ref": "#/definitions/flags"
    },

    "channels": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["name", "level", "flags"],
        "properties": {
          "name": { "type": "string" },
          "enable": { "type": "boolean" },
          "level": {
            "type": "string",
            "enum": ["debug", "info", "warn", "error", "critical"]
          },
          "flags": { "type": "string" },
          "link": { "type": "string" },
          "build": {
            "type": "string",
            "enum": ["any", "debug", "release"]
          },
          "platform": {
            "type": "string",
            "enum": ["any", "windows", "linux", "macos"]
          },
          "backends": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["type"],
              "properties": {
                "type": { "type": "string" },
                "build": {
                  "type": "string",
                  "enum": ["any", "debug", "release"]
                },
                "platform": {
                  "type": "string",
                  "enum": ["any", "windows", "linux", "macos"]
                },
                "append": { "type": "boolean" },
                "file": { "type": "string" },
                "max-size": { "type": "string" },
                "max-parts": { "type": "integer", "minimum": 1 },
                "rotation": {
                  "type": "string",
                  "enum": ["daily", "hourly", "size"]
                }
              },
              "additionalProperties": false
            }
          }
        },
        "additionalProperties": false
      }
    }
  },
  "definitions": {
    "flags": {
      "type": "object",
      "additionalProperties": {
        "type": "object",
        "properties": {
          "Inherit": { "type": "string" },
          "Timestamp": { "type": ["string", "integer"] },
          "Signature": { "type": "boolean" },
          "Location": { "type": ["string", "integer"] },
          "Method": { "type": "boolean" },
          "Eol": { "type": "boolean" },
          "ErrorPrefix": { "type": "boolean" },
          "Duration": { "type": "boolean" },
          "ThreadID": { "type": "boolean" },
          "ProcessID": { "type": "boolean" },
          "Channel": { "type": "boolean" },
          "Highlight": { "type": "boolean" },
          "Console": { "type": ["string", "integer"] },
          "DisableLink": { "type": "boolean" },
          "ThreadTransition": { "type": "boolean" },
          "Subsystem": { "type": "boolean" }
        },
        "additionalProperties": false
      }
    }
  },
  "additionalProperties": false
}
```
