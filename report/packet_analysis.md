# Module 2 Assignment — Packet Analysis
## Task 4: Wire-Level Protocol Annotation

**Student Name:** Atharva Rajadhyaksha  
**Student ID:** 101041016  
**Date:** 28-05-2026  

---

## 4.2 MQTT Packet Annotations

### CONNECT Packet

| Field | Offset (bytes) | Raw Hex | Decoded Value |
|-------|---------------|---------|---------------|
| Frame type + flags (byte 1) | 0 | `10` | Type=CONNECT (1), flags=0000 |
| Remaining length (byte 2) | 1 | `45` | 69 bytes |
| Protocol name length | 2–3 | `00 04` | 4 |
| Protocol name | 4–7 | `4D 51 54 54` | "MQTT" |
| Protocol version | 8 | `04` | MQTT v3.1.1 |
| Connect flags | 9 | `2C` | Will enabled, Will QoS = 1, Will retain enabled |
| Keep-alive | 10–11 | `00 3C` | 60 seconds |
| Client ID length | 12–13 | `00 1A` | 26 |
| Client ID | 14–… | `73 6D …` | "smartfactory-publisher-001" |

**Connect Flags byte breakdown (0x2C = 0010 1100):**

| Bit | Name | Value | Meaning |
|-----|------|-------|---------|
| 7 | Username flag | 0 | Not set |
| 6 | Password flag | 0 | Not set |
| 5 | Will retain | 1 | Enabled — broker retains LWT message |
| 4–3 | Will QoS | 01 | QoS 1 — LWT delivered at-least-once |
| 2 | Will flag | 1 | Enabled — LWT configured |
| 1 | Clean session | 0 | Disabled — persistent session |
| 0 | Reserved | 0 | Always 0 |

The clean session bit being 0 confirms the publisher uses a persistent session (Client ID `smartfactory-publisher-001`), meaning the broker retains subscriptions and queued QoS 1/2 messages across reconnections.

---

### QoS 1 PUBLISH Packet

| Field | Offset (bytes) | Raw Hex | Decoded Value |
|-------|---------------|---------|---------------|
| Fixed header byte 1 | 0 | `32` | Type=PUBLISH (3), DUP=0, QoS=1, RETAIN=0 |
| Remaining length | 1–2 | `A1 01` | 161 bytes |
| Topic length | 3–4 | `00 19` | 25 |
| Topic string | 5–29 | `66 61 63 …` | "factory/line1/temperature" |
| Packet Identifier | 30–31 | `C2 59` | 49753 |
| Payload | 32–end | `7B 22 6C …` | `{"line":"line1","sensor":"temperature","value":70.642,...}` |

**Fixed header byte 1 bit expansion (0x32 = 0011 0010):**

| Bits 7–4 (packet type) | Bit 3 (DUP) | Bits 2–1 (QoS) | Bit 0 (RETAIN) |
|------------------------|-------------|----------------|----------------|
| `0011` = PUBLISH (3)   | `0` = First delivery | `01` = QoS 1 | `0` = Not retained |

The DUP flag being 0 confirms this is the first delivery attempt. If the PUBACK were lost and the broker retransmitted, the DUP flag would be set to 1 on the re-sent copy.

---

### PUBACK Packet

| Field | Offset | Raw Hex | Decoded Value |
|-------|--------|---------|---------------|
| Fixed header | 0 | `40` | Type=PUBACK (4), flags=0000 |
| Remaining length | 1 | `02` | 2 bytes |
| Packet Identifier | 2–3 | `C2 59` | 49753 |

**Packet Identifier match:** PUBLISH PKT ID = **49753** · PUBACK PKT ID = **49753** · **Match: YES ✓**

The matching Packet Identifier confirms the broker successfully received and stored the temperature reading before acknowledging. After this ACK, the publisher can discard the in-flight message from its local queue.

---

## 4.3 CoAP Packet Annotations

### CON GET Request

```
Bytes: 42 01 C2 88  E4 5B  39 6C 6F ...
       [   Header   ] [Token] [Options...]
```

| Field | Bits/Bytes | Raw Value | Decoded Value |
|-------|-----------|-----------|---------------|
| Version (bits 7–6) | 2 bits | `01` | Version 1 (always 1 per RFC 7252) |
| Type (bits 5–4) | 2 bits | `00` | 0 = CON (Confirmable) |
| TKL (bits 3–0) | 4 bits | `0010` | Token length = 2 bytes |
| Code (byte 1) | 8 bits | `01` | 0.01 = GET |
| Message ID (bytes 2–3) | 16 bits | `C2 88` | 49800 |
| Token (bytes 4–5) | 2 bytes | `E4 5B` | 0xE45B |
| Option Delta | 4 bits | `0011` | Delta = 3 → Option# = 3 (Uri-Host) |
| Option Length | 4 bits | `1001` | 9 bytes |
| Option Value | 9 bytes | `6C 6F 63 61 6C 68 6F 73 74` | "localhost" |

**Byte 0 full bit expansion (0x42 = 0100 0010):**

| Bit 7 | Bit 6 | Bit 5 | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 |
|-------|-------|-------|-------|-------|-------|-------|-------|
| Ver   | Ver   | T     | T     | TKL   | TKL   | TKL   | TKL   |
| `0`   | `1`   | `0`   | `0`   | `0`   | `0`   | `1`   | `0`   |

The Uri-Path options following Uri-Host use delta encoding: each subsequent option number is expressed as a delta relative to the previous one, not as an absolute value. This keeps option headers compact for deeply nested paths like `/factory/line1/temperature`.

---

### ACK 2.05 Content Response

| Field | Bytes | Raw Hex | Decoded Value |
|-------|-------|---------|---------------|
| Fixed header byte 0 | 0 | `62` | Ver=01, T=10 (ACK), TKL=2 |
| Code (byte 1) | 1 | `45` | 2.05 = Content |
| Message ID | 2–3 | `C2 88` | 49800 — matches request? **YES ✓** |
| Token | 4–5 | `E4 5B` | 0xE45B — matches request? **YES ✓** |
| Option: Content-Format | — | `61 32` | Option# = 12, Value = 50 (application/json) |
| Payload Marker | — | `FF` | 0xFF — separates options from payload |
| Payload | after `FF` | `7B 22 76 61 …` | `{"value":73.647,"unit":"C","ts":"2026-05-28T20:34:56+00:00"}` |

The Token match between request and response is how CoAP correlates replies to outstanding requests without maintaining a connection. The 0xFF Payload Marker is mandatory when a payload is present and must not appear inside option values.

---

### Observe Notification

| Field | Value |
|-------|-------|
| Observe option number | 6 |
| Observe sequence value | Sequentially increasing (observed: 1, 2, 3, 4 …) |
| Message type | CON (Confirmable) |
| Response code | 2.05 Content |

Each notification reuses the original registration Token (0xE45B) so the client can match it back to the correct Observe subscription. A new Message ID is assigned for each notification to allow independent ACK tracking. The sequence number in the Observe option allows the client to detect stale notifications (i.e. a notification with a lower sequence number than the last received should be discarded).

---

## 4.4 AMQP Frame Annotations

> **Note:** Task 3 (AMQP) was not attempted as per course instructions. The annotations below are completed conceptually based on the AMQP 0-9-1 wire specification (RabbitMQ documentation) for reference.

### basic.publish Method Frame

```
Bytes: 01  00 01  00 00 00 NN  [payload]  CE
       [T] [Ch]  [Payload Sz] [........] [End]
```

| Field | Bytes | Raw Hex | Decoded Value |
|-------|-------|---------|---------------|
| Frame Type | 0 | `01` | 1 = Method frame |
| Channel | 1–2 | `00 01` | Channel 1 |
| Payload Size | 3–6 | `00 00 00 NN` | N bytes (varies) |
| Class ID | 7–8 | `00 3C` | 60 = basic |
| Method ID | 9–10 | `00 28` | 40 = basic.publish |
| Reserved (ticket) | 11–12 | `00 00` | Unused |
| Exchange name length | 13 | `0D` | 13 |
| Exchange name | 14–26 | `69 6F 74 …` | "iot.telemetry" |
| Routing key length | 27 | `17` | 23 |
| Routing key | 28–50 | `66 61 63 …` | "factory.line1.temperature" |
| Mandatory + Immediate | 51 | `00` | mandatory=0, immediate=0 |
| Frame End | last | `CE` | 0xCE ✓ |

---

### Content Header Frame

| Field | Bytes | Raw Hex | Decoded Value |
|-------|-------|---------|---------------|
| Frame Type | 0 | `02` | 2 = Header frame |
| Channel | 1–2 | `00 01` | Channel 1 |
| Payload Size | 3–6 | `00 00 00 NN` | N bytes |
| Class ID | 7–8 | `00 3C` | 60 = basic |
| Weight | 9–10 | `00 00` | Unused (always 0) |
| Body Size | 11–18 | `00 … NN` | Body length in bytes |
| Property Flags | 19–20 | `90 00` | delivery-mode and content-type set |
| delivery_mode | — | `02` | 2 = Persistent (survives broker restart) |
| content_type length | — | `10` | 16 |
| content_type | — | `61 70 70 …` | "application/json" |
| Frame End | last | `CE` | 0xCE ✓ |

---

### Heartbeat Frame

| Field | Value |
|-------|-------|
| Frame Type | `08` (8 = Heartbeat) |
| Channel | `00 00` (always channel 0) |
| Payload Size | `00 00 00 00` (0 bytes) |
| Payload | *(empty)* |
| Frame End | `CE` |

**Why is the Heartbeat payload empty?**

The sole purpose of a Heartbeat frame is to prove that the TCP connection between broker and client is still alive — it carries no application data. Including a payload would add unnecessary overhead for a liveness signal that needs to be sent every few seconds; an empty frame (just 8 bytes total) achieves the same goal with minimal bandwidth cost.

---

*Module 2 Assignment — Real-Time Data Analytics for IoT · Atharva Rajadhyaksha · 101041016*
