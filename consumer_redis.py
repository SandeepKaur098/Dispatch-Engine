import json
import redis
import time
from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable

# Docker Network Connection
redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

# Bulletproof Kafka Connection Loop
print("⏳ Connecting Consumer to Kafka Broker...")
while True:
    try:
        consumer = KafkaConsumer(
            'driver_locations',
            bootstrap_servers=['localhost:9092'],
            value_deserializer=lambda v: json.loads(v.decode('utf-8'))
        )
        print("✅ Consumer successfully connected to Kafka!")
        break
    except NoBrokersAvailable:
        print(" Kafka is still booting... Consumer retrying in 5 seconds.")
        time.sleep(5)

print("Redis Ingestion Consumer is online and listening to Kafka...")

try:
    for message in consumer:
        data = message.value
        driver_id = data['driver_id']
        lat = data['latitude']
        lon = data['longitude']

        # Bypasses python library conflicts natively
        redis_client.execute_command("GEOADD", "active_drivers", lon, lat, driver_id)

except KeyboardInterrupt:
    print("\nConsumer stopped.")