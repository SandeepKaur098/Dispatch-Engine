# Real-Time Spatial Dispatch Engine

A high-throughput, event-driven dispatch system designed for real-time driver-passenger matchmaking in ride-hailing platforms.

The system processes continuous GPS updates, maintains a live spatial index of active drivers, and performs low-latency nearest-driver assignment using a native C++ computation engine integrated with Python.

---

## Live Demo

**Dashboard:** *[Add deployed link here]*

---

## Problem Statement

In large-scale ride-hailing systems, thousands of drivers continuously send GPS updates while passengers simultaneously create ride requests.

Traditional architectures that directly query relational databases for every location update and driver search quickly become bottlenecks due to:

* High write frequency
* Expensive geographical calculations
* Database contention under concurrent load
* Increased response latency

This project solves the problem by separating data ingestion, caching, matchmaking, and visualization into independent components connected through an event-driven pipeline.

---

## Key Features

* Real-time GPS telemetry simulation
* Event-driven architecture using Apache Kafka
* Redis geospatial indexing for ultra-fast driver lookup
* Native C++ matchmaking engine using Haversine distance calculations
* Python-C++ interoperability through FFI (`ctypes`)
* Live monitoring dashboard using FastAPI and WebSockets
* Dockerized infrastructure for reproducible deployment
* Sub-millisecond dispatch latency

---

## Technology Stack

### Infrastructure

* Docker
* Docker Compose

### Messaging Layer

* Apache Kafka

### Data Layer

* Redis
* Redis Geospatial Indexing (GEOADD, GEOSEARCH)

### Backend

* Python 3.10+
* kafka-python
* redis-py
* ctypes

### High-Performance Compute Layer

* C++
* Dynamic Link Library (DLL)

### API & Real-Time Communication

* FastAPI
* Uvicorn
* WebSockets

### Frontend

* HTML
* CSS
* JavaScript
* Leaflet.js

---

# System Architecture

```text
GPS Simulator
      │
      ▼
Apache Kafka
(driver_locations, ride_requests)
      │
      ▼
Kafka Consumers
      │
      ▼
Redis Geospatial Cache
      │
      ▼
C++ Matchmaking Engine
(Haversine Distance)
      │
      ▼
Driver Assignment
      │
      ▼
FastAPI + WebSockets
      │
      ▼
Live Dashboard
```

---

## How the System Works

### 1. Telemetry Generation

A Python simulator continuously generates:

* Driver GPS coordinates
* Driver movement updates
* Passenger ride requests

The generated events are published into Kafka topics.

```text
driver_locations
ride_requests
```

---

### 2. Event Streaming with Kafka

Kafka acts as the central event broker.

Instead of directly writing data into a database, all telemetry is first streamed through Kafka.

Benefits:

* Decouples producers and consumers
* Handles traffic spikes efficiently
* Prevents backend overload
* Enables scalable event processing

---

### 3. Real-Time Spatial Indexing

A dedicated consumer subscribes to the driver location stream.

For every incoming GPS update:

1. Message is consumed from Kafka
2. Coordinates are extracted
3. Redis GEOADD updates the driver's location

Example:

```text
Driver ID: 101
Latitude : 28.6139
Longitude: 77.2090
```

Stored inside:

```text
active_drivers
```

Redis automatically converts coordinates into geospatial hashes for efficient proximity searches.

---

### 4. Driver Discovery

When a ride request arrives:

```text
Passenger Location
      │
      ▼
Redis GEOSEARCH
```

The system instantly retrieves nearby drivers within a predefined search radius.

This dramatically reduces the search space before performing distance calculations.

---

### 5. Native C++ Matchmaking Engine

The nearby-driver candidate list is passed from Python to C++ using Foreign Function Interface (FFI).

Using `ctypes`, Python maps driver data into a C-compatible memory structure and transfers it directly to the native engine.

The C++ module computes:

* Great-circle distance
* Shortest route candidate
* Closest available driver

using the Haversine formula.

The winning driver ID is returned back to Python.

---

### 6. Driver Assignment

After selecting the nearest driver:

* Assignment is generated
* Driver is removed from the available pool
* Redis state is updated

This prevents duplicate assignments.

---

### 7. Live Visualization

FastAPI maintains a persistent WebSocket connection with the browser.

The dashboard:

* Displays active drivers
* Shows ride requests
* Visualizes search radius
* Streams system logs
* Updates positions in real time

No page refreshes are required.

---

# Performance Benchmark

### Test Configuration

* 10,000 active drivers
* Redis geospatial index
* 10,000 sequential dispatch queries

### Results

| Metric          | Value               |
| --------------- | ------------------- |
| Throughput      | 2,065 matches/sec   |
| Average Latency | 0.48 ms             |
| Active Drivers  | 10,000              |
| Query Type      | Spatial Matchmaking |

---

# Project Structure

```text
DispatchEngine/
│
├── docker-compose.yml
├── simulator.py
├── consumer_redis.py
├── main_dispatcher.py
├── dashboard.py
├── stress_benchmark.py
├── run_all.py
│
├── matchmaker.cpp
├── engine.dll
│
└── README.md
```

### File Description

| File                | Purpose                                      |
| ------------------- | -------------------------------------------- |
| docker-compose.yml  | Starts Kafka and Redis containers            |
| simulator.py        | Generates driver telemetry and ride requests |
| consumer_redis.py   | Consumes Kafka events and updates Redis      |
| main_dispatcher.py  | Coordinates Kafka, Redis and C++ engine      |
| matchmaker.cpp      | Native matchmaking implementation            |
| engine.dll          | Compiled C++ distance engine                 |
| dashboard.py        | FastAPI WebSocket dashboard                  |
| stress_benchmark.py | Performance benchmarking utility             |
| run_all.py          | Launches the entire system                   |

---

# Local Setup

## Prerequisites

* Python 3.10+
* Docker Desktop
* Git

---

## Clone Repository

```bash
git clone https://github.com/SandeepKaur098/DispatchEngine.git

cd DispatchEngine
```

---

## Start Infrastructure

```bash
docker compose up -d
```

This launches:

* Apache Kafka
* Redis

---

## Install Dependencies

```bash
pip install kafka-python redis fastapi uvicorn websockets
```

---

## Run the System

```bash
python run_all.py
```

---

## Open Dashboard

```text
http://localhost:8000
```

---

# Learning Outcomes

This project helped me gain hands-on experience with:

* Event-driven architectures
* Distributed messaging systems
* Redis geospatial indexing
* Real-time data pipelines
* Python-C++ interoperability
* WebSockets and live dashboards
* High-performance backend design
* Low-latency dispatch systems

---

# Future Improvements

* Multi-city driver partitioning
* Dynamic surge pricing engine
* Demand prediction using machine learning
* Route optimization
* Multi-node Kafka deployment
* Kubernetes orchestration
* Driver ETA prediction

---

## Author

**Sandeep Kaur**

B.Tech Computer Science Engineering

GitHub: https://github.com/SandeepKaur098
