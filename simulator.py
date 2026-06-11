import time
import random
import json
import redis
from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable

# Docker Network Connection for Redis
redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

# Bulletproof Kafka Connection Loop
print("⏳ Connecting Simulator to Kafka Broker...")
while True:
    try:
        producer = KafkaProducer(
            bootstrap_servers=['localhost:9092'],
            value_serializer=lambda v: json.dumps(v).encode('utf-8')    
        )
        print("✅ Simulator successfully connected to Kafka!")
        break
    except NoBrokersAvailable:
        print("⚠️ Kafka is still booting... Simulator retrying in 5 seconds.")
        time.sleep(5)

LAT_MIN, LAT_MAX = 30.28, 30.44
LON_MIN, LON_MAX = 76.29, 76.45

drivers = {f"driver_{i:03d}": {"lat": random.uniform(LAT_MIN, LAT_MAX), "lon": random.uniform(LON_MIN, LON_MAX)} for i in range(1, 51)}

print("🚀 City Data Simulator Online. Generating Traffic...")

try:
    while True:
        raw_speed = redis_client.get("sim_speed")
        try:
            current_speed = int(raw_speed) if raw_speed is not None else 1
        except ValueError:
            current_speed = 1

        for driver_id in drivers:
            drivers[driver_id]["lat"] += random.uniform(-0.002, 0.002)
            drivers[driver_id]["lon"] += random.uniform(-0.002, 0.002)
            
            producer.send('driver_locations', {
                'driver_id': driver_id,
                'latitude': drivers[driver_id]["lat"],
                'longitude': drivers[driver_id]["lon"]
            })

        for _ in range(current_speed):
            req_id = f"req_{int(time.time())}_{random.randint(100, 999)}"
            user_lat = random.uniform(LAT_MIN, LAT_MAX)
            user_lon = random.uniform(LON_MIN, LON_MAX)
            
            producer.send('ride_requests', {
                'request_id': req_id,
                'user_latitude': user_lat,
                'user_longitude': user_lon
            })
            
            redis_client.rpush("ui_requests", f"[{req_id[-4:]}] at ({user_lat:.3f}, {user_lon:.3f})")

        producer.flush()
        time.sleep(1)

except KeyboardInterrupt:
    print("\n🛑 Simulator stopped.")