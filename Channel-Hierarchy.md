# Channel Links and Routing Chains

Channels in logme may be connected into routing chains, but they **do not form an inheritance hierarchy**.

Each channel is an independent configuration unit.

---

## Channel Independence

For every channel:

- **OutputFlags** are defined per-channel
- **Level** (severity filter) is defined per-channel
- **Enabled / disabled state** is defined per-channel via `SetEnabled(bool)`

There is **no inheritance** of configuration between channels:

- Linked source channels do **not** inherit `OutputFlags`
- Linked source channels do **not** inherit `Level`
- Linked source channels do **not** inherit enabled/disabled state

---

## Message Processing Flow

When a log message is emitted to a channel, the following steps occur:

1. **Enabled check**  
   If the channel is disabled, processing stops immediately.

2. **Level check**  
   The message level is compared against the channel level.  
   If the message level is lower than the channel level, processing stops.

3. **Local output**  
   The channel processes the message using **its own** `OutputFlags`, backends,
   and formatting rules.

4. **Link propagation**  
   If the channel has a link target, the message is forwarded to that linked channel,
   where the same sequence of checks and processing is applied again
   using the **linked channel configuration**.

Each channel in the chain processes the message **independently**, based solely
on its own configuration.

---

## Routing vs Inheritance

Channel links define **routing**, not inheritance.

This distinction is important:

- Routing controls **where** messages flow
- Configuration controls **how** each channel handles messages

As a result:
- Multiple channels may output the same message differently
- A linked target channel may accept or reject messages independently of the source channel
- Disabling a channel does not affect other channels in the routing chain

---

## Typical Use Cases

- Routing messages from multiple logical channels into a shared output channel
- Applying different formatting or levels at different stages of routing
- Temporarily disabling parts of the logging graph without reconfiguration
