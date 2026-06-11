#!/bin/bash

# 1. Start Redis in the background
redis-server --daemonize yes
echo "Redis started."

# 2. Setup and Start Kafka (KRaft mode)
echo "Starting Kafka..."
KAFKA_DIR="/opt/kafka"
cd $KAFKA_DIR
bin/kafka-storage.sh format -t $(bin/kafka-storage.sh random-uuid) -c config/kraft/server.properties
bin/kafka-server-start.sh -daemon config/kraft/server.properties
cd /app

echo "Waiting 15 seconds for Kafka to initialize..."
sleep 15

# 3. Compile the C++ Engine
echo "Compiling C++ Matchmaker to Linux Shared Object (.so)..."
g++ -fPIC -shared -o engine.so matchmaker.cpp

# 4. Launch Python Microservices
echo "Starting Python Data Pipeline..."
python consumer_redis.py &
python main_dispatcher.py &
python simulator.py &

# 5. Launch the Dashboard
echo "🚀 Launching Dashboard on port 7860..."
python dashboard.py