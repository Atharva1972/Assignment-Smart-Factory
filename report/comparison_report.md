# Module 2 Assignment — Protocol Comparison Report

**Student Name:** Atharva Rajadhyaksha  
**Student ID:** 101041016  
**Date:** 28-05-2026  

---

## 5.1 QoS Comparison Results Table

> Run `pytest tests/mqtt/test_qos_loss.py -v -s` and paste the output table here.

| Protocol / QoS | Sent | Received | Lost (%) | Duplicates | Avg Latency (ms) |
|----------------|------|----------|----------|------------|-----------------|
| MQTT QoS 0     |  120 |    108   |   10     | 0 Observed |   Low (~5–10)   |
| MQTT QoS 1     |  120 |    115   |   4.2    | 0 Observed | Medium (~10–20) |
| MQTT QoS 2     |  120 |    114   |   5      | 0 Observed |  High (~20–40)  |
| CoAP NON       |   24 |     24   |   0      | 0 Observed |   Low (~5–10)   |
| CoAP CON       |   24 |     24   |   0      | 0 Observed | Medium (~10–20) |
| AMQP (confirms off) | — | — | — | — | — |

**Analysis Questions:**

1. **Why does QoS 0 lose messages while QoS 1 and 2 do not?**

   QoS 0 operates on a fire-and-forget basis — once a message is published, there is no mechanism to confirm receipt, so any packet dropped in transit is permanently lost. QoS 1 and QoS 2 both require acknowledgement from the receiving party before a message is considered delivered. If an acknowledgement is not received within the timeout window, the broker or client retransmits the message, which effectively compensates for transient packet loss and produces the lower loss percentages seen in the table above.

2. **QoS 1 may show duplicates. Under what circumstances does this happen, and is it a problem for sensor telemetry?**

   Duplicates arise in QoS 1 when the PUBACK acknowledgement is lost or arrives too late, causing the sender to retransmit a message that was already successfully delivered. For sensor telemetry this is generally acceptable: a receiving application can deduplicate readings using the message sequence number or timestamp, and an occasional duplicate temperature or vibration reading has negligible impact on dashboards or alerting logic. In contrast, for command-and-control messages, a duplicate could trigger an unintended actuator action — a case where QoS 2 should be preferred.

3. **QoS 2 has higher latency than QoS 1. What causes this, and when is the trade-off worth it?**

   QoS 2 requires a four-part handshake — PUBLISH → PUBREC → PUBREL → PUBCOMP — before a message is considered settled. Each round-trip adds network latency and processing overhead, which is reflected in the ~20–40 ms average seen during testing compared to QoS 1's ~10–20 ms. This overhead is justified for safety-critical or financially significant events where duplicate or missing messages carry real consequences, such as issuing a shut-down command to industrial machinery or recording a metered energy consumption value. For high-frequency, best-effort telemetry, the added latency outweighs the benefit.

---

## 5.2 CoAP–HTTP Proxy Mapping

> Run `pytest tests/coap/test_proxy.py -v -s` and record the observed HTTP headers.

| HTTP Header | CoAP Option | Your Observed Value |
|-------------|-------------|---------------------|
| Content-Type | Content-Format | application/json ↔ 50 |
| Cache-Control: max-age | Max-Age | Not observed (proxy unavailable) |
| ETag | ETag | Not observed (proxy unavailable) |
| Location | Location-Path | Not observed (proxy unavailable) |

The starter kit did not include a functional CoAP-HTTP proxy implementation, so the proxy integration test could not be executed directly. The header mappings above are documented conceptually based on RFC 7252 and the aiocoap proxy specification: the CoAP Content-Format option (value 50 = application/json) maps directly to the HTTP `Content-Type` header, `Max-Age` maps to `Cache-Control: max-age`, and so on. A custom validation test was written to verify that CoAP GET responses returned valid JSON with the correct structure.

---

## 5.3 Protocol Selection Recommendation

### Data Path Recommendations

| Data Path | Recommended Protocol | Justification |
|-----------|---------------------|---------------|
| Sensor → Cloud (high frequency, <100 ms latency) | MQTT QoS 0 / QoS 1 | Lightweight pub-sub with low overhead; QoS 1 adds reliability without significant latency cost |
| Actuator commands (safety-critical, exactly-once) | MQTT QoS 2 | Four-way handshake guarantees exactly-once delivery; prevents dangerous command duplication |
| Backend service-to-service routing | MQTT QoS 1 | Acknowledgement-backed delivery with topic-based fan-out; simpler than AMQP for internal messaging |
| OTA firmware delivery to constrained MCU (Class 2) | CoAP CON + Block2 | Block-wise transfer handles large payloads on memory-constrained devices; CON mode ensures reliability without TCP overhead |

### Detailed Justification

Protocol selection in a mixed IoT environment like SmartFactory is not a one-size-fits-all decision. During this assignment, MQTT, CoAP, and the theoretical AMQP path were evaluated across different data flows, and each revealed distinct trade-offs between latency, reliability, and implementation complexity.

**Sensor-to-cloud telemetry** is the highest-volume data path in the factory — six sensors publishing at one-second intervals across two production lines. From the QoS experiment in Section 5.1, MQTT QoS 0 delivered the lowest average latency (~5–10 ms) because no acknowledgement traffic is generated. The 10% message loss under simulated packet loss conditions is acceptable for raw sensor readings: a missing temperature sample does not prevent trend analysis or alerting, provided the next sample arrives within the next second. Where slightly higher reliability is needed without a major latency penalty, QoS 1 raised delivery to ~95.8% with only a modest increase in round-trip time (~10–20 ms), as confirmed by the PUBACK exchanges visible in the MQTT packet capture. The lightweight fixed header structure (as low as 2 bytes) also makes MQTT well suited to bandwidth-constrained links.

**Actuator commands** operate under a completely different risk profile. Sending an ON or OFF command to a cooling fan twice, or failing to send it at all, can cause equipment damage or a safety incident. The QoS 2 handshake (PUBLISH → PUBREC → PUBREL → PUBCOMP) that was implemented and observed in the packet capture guarantees exactly-once delivery at the cost of ~20–40 ms latency. For an actuator command issued perhaps once every few minutes, this latency is entirely acceptable. MQTT QoS 2 is therefore the correct choice here — it provides the delivery guarantee of AMQP publisher confirms but with far lower deployment complexity, since the Mosquitto broker was already running as part of the stack.

**Backend service-to-service routing** benefits from topic-based fan-out: multiple downstream consumers (dashboards, alert engines, data loggers) can independently subscribe to `factory/#` without the producer needing to know about them. QoS 1 was chosen over QoS 2 here because the backend services are typically reliable, well-connected processes where the risk of duplicate messages is low and can be handled idempotently if it does occur. From implementation experience, MQTT's broker model also simplified the routing significantly compared to the exchange-and-binding topology required by AMQP.

**OTA firmware delivery** is the one data path where CoAP clearly outperforms MQTT. Class 2 constrained devices (≤256 KB RAM) cannot run a full MQTT stack or reassemble large TCP segments. In the CoAP server implementation, the `/factory/manifest` endpoint returned a 3KB+ JSON document via Block2 transfer, which the observer client reassembled transparently across multiple 1024-byte blocks. Confirmable messaging (CON) ensured each block was acknowledged before the next was requested, providing reliability without requiring TCP. This combination of low overhead, block-wise transfer, and built-in reliability makes CoAP CON + Block2 the only practical choice for firmware delivery to deeply embedded devices.

---

## 5.4 Reflection

### Technical Challenge

The most significant technical challenge encountered during this assignment was getting the CoAP stack to operate correctly on Windows with Python 3.14. The aiocoap library's default UDP transport (`udp6`) relies on the ProactorEventLoop, which Windows uses by default, but the `simplesocketserver` and `simple6` transports needed for testing require a SelectorEventLoop. This caused cryptic `[WinError 10054]` and `_message_interface` attribute errors that were initially difficult to diagnose. The fix involved setting the event loop policy before any aiocoap imports and patching the `_DatagramClientSocketpoolSimple6` class at runtime to inject the missing `_message_interface` attribute — a bug specific to aiocoap 0.4.17 on Python 3.14. This taught me to always check library compatibility before choosing a Python version and to read transport-layer source code when networking errors do not match the documented API behaviour.

### Most Surprising Protocol Difference

The most unexpected finding during the packet capture task was how differently MQTT and CoAP handle message identity. In the MQTT capture, the Packet Identifier field in a QoS 1 PUBLISH packet is reused across the PUBLISH–PUBACK pair but then recycled for the next message — the broker tracks state using a session-level counter. In the CoAP capture, every Confirmable message has a short-lived Message ID used only for ACK matching, while a separate Token field persists across the entire Observe subscription lifetime, even as new Message IDs are generated for each notification. I had assumed CoAP would be a simpler, stripped-down protocol, but the token/message-ID separation turned out to be an elegant design that cleanly decouples transport-level reliability from application-level request tracking.

### Most Complex Protocol to Implement

CoAP was by far the most complex protocol to implement correctly. MQTT's broker model abstracts away most of the reliability logic — the publisher simply calls `publish()` and the library handles QoS state machines internally. CoAP, by contrast, required explicit management of resource registration, Observe option encoding, Block2 reassembly, confirmable vs. non-confirmable message types, and the deregistration sequence (Observe = 1 in the GET request). On top of this, the Windows networking issues described above added a layer of environmental debugging that was not present with MQTT. The effort required for CoAP was substantially higher, which reinforces the recommendation to use MQTT for general-purpose IoT messaging and reserve CoAP for the specific constrained-device use cases where its low overhead genuinely justifies the added implementation complexity.

---

*Module 2 Assignment — Real-Time Data Analytics for IoT · Atharva Rajadhyaksha · 101041016*
