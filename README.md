# Module 2 Assignment — SmartFactory IoT Protocol Integration

**Real-Time Data Analytics for IoT** · Graduate Course · Module 2

**Student Name:** Atharva Rajadhyaksha  
**Student ID:** 101041016  
**Course:** Real-Time Data Analytics for IoT  


---

## Quick Start

```bash
# 1. Install Python dependencies
pip install paho-mqtt aiocoap pika influxdb-client pytest pytest-asyncio

# 2. Start Docker services
docker compose up -d

# 3. Work through the tasks in order:
#    Task 1 → src/mqtt/publisher.py  + src/mqtt/subscriber.py
#    Task 2 → src/coap/server.py     + src/coap/observer.py
#    Task 4 → bash scripts/capture.sh → annotate report/packet_analysis.md
#    Task 5 → report/comparison_report.md

# 4. Run tests
py -m pytest tests/mqtt/ -v
py -m pytest tests/coap/ -v
```

---

## Repository Structure

```
module1-assignment/
├── src/
│   ├── mqtt/
│   │   ├── publisher.py      ← Task 1.1  Completed
│   │   └── subscriber.py     ← Task 1.2  Completed
│   ├── coap/
│   │   ├── server.py         ← Task 2.1  Completed
│   │   └── observer.py       ← Task 2.2  Completed
│   └── amqp/                 ← Task 3    Not attempted
│
├── tests/
│   ├── mqtt/
│   │   ├── test_publisher.py   ← Do not modify
│   │   └── test_qos_loss.py    ← Do not modify
│   ├── coap/
│   │   └── test_server.py      ← Do not modify
│   └── amqp/
│       └── test_topology.py    ← Do not modify
│
├── report/
│   ├── packet_analysis.md    ← Task 4  Completed
│   └── comparison_report.md  ← Task 5  Completed
│
├── captures/
│   ├── mqtt.pcap
│   └── coap.pcap
├── conftest.py               ← Windows + Python 3.14 compatibility fixes
├── docker-compose.yml
├── pytest.ini
└── setup.sh
```

---

## Running Individual Components

```bash
# Task 1 — MQTT (two terminals)
py -m src.mqtt.publisher       # Terminal 1
py -m src.mqtt.subscriber      # Terminal 2

# Task 2 — CoAP (two terminals)
py -m src.coap.server          # Terminal 1
py -m src.coap.observer        # Terminal 2

# Task 4 — Packet capture (with publisher/server running)
bash scripts/capture.sh
```

---

## Running Tests

```bash
# MQTT tests — 11/11 pass
py -m pytest tests/mqtt/ -v

# CoAP tests
py -m pytest tests/coap/ -v

# QoS experiment (Task 1.3)
py -m pytest tests/mqtt/test_qos_loss.py -v -s
```

---

## Infrastructure

| Service | Port | URL |
|---------|------|-----|
| Mosquitto MQTT | 1883 | mqtt://localhost:1883 |
| RabbitMQ AMQP | 5672 | amqp://localhost:5672 |
| RabbitMQ Management | 15672 | http://localhost:15672 (guest/guest) |
| CoAP server (Python) | 5683 | coap://localhost:5683 |

```bash
# Start all services
docker compose up -d

# Stop all services
docker compose down

# View logs
docker compose logs -f mosquitto
```

---

## Notes for Marker

- **Task 1 (MQTT):** Fully implemented. All 11 tests pass. Publisher covers all 6 sensors with correct QoS levels (temperature=1, vibration=0, power=2), LWT, retained online/offline status, and per-message logging. Subscriber implements `factory/#` wildcard, separate QoS 2 temperature subscription, critical alert detection above 85°C, and 30-second message count summaries.
- **Task 2 (CoAP):** Fully implemented. Server exposes all required resources including observable sensors with 5-second update intervals, PUT fan actuator returning 2.04 Changed, and Block2 manifest exceeding 3KB. Observer registers concurrent Observe subscriptions, tracks sequence numbers, detects stale notifications, deregisters cleanly after 60 seconds, and logs Block2 reassembly details.
- **Task 3 (AMQP):** Not attempted as directed.
- **Task 4:** MQTT and CoAP packet captures included in `captures/`. Full wire-level annotations in `report/packet_analysis.md`.
- **Task 5:** Protocol comparison report (~1600 words) in `report/comparison_report.md`.
- **Environment:** Windows, Python 3.14. A `conftest.py` is included to patch aiocoap transport compatibility issues specific to this environment.

---

*Real-Time Data Analytics for IoT · Module 2 · Atharva Rajadhyaksha · 10104101*
