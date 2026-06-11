import json
import redis
import ctypes
import os
import platform
import time
from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable

# 1. Define C-compatible structure for the FFI bridge
class DriverStruct(ctypes.Structure):
    _fields_ = [("id", ctypes.c_int), ("lat", ctypes.c_double), ("lon", ctypes.c_double)]

# 2. Dynamic loader: Linux uses .so, Windows uses .dll
lib_ext = "so" if platform.system() == "Linux" else "dll"
dll_path = os.path.join(os.path.dirname(__file__), f"engine.{lib_ext}")

try:
    engine = ctypes.CDLL(dll_path)
    engine.find_best_driver.argtypes = [
        ctypes.c_double, ctypes.c_double, ctypes.POINTER(DriverStruct), 
        ctypes.c_int, ctypes.POINTER(ctypes.c_double)
    ]
    engine.find_best_driver.restype = ctypes.c_int
except OSError:
    print(f"Error: Could not load C++ library at {dll_path}.")
    exit(1)

# 3. Docker Network Connection for Redis
redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

# 4. Bulletproof Kafka Connection Loop
print("⏳ Connecting to Kafka Broker...")
while True:
    try:
        request_consumer = KafkaConsumer(
            'ride_requests',
            bootstrap_servers=['localhost:9092'],
            auto_offset_reset='latest',
            value_deserializer=lambda v: json.loads(v.decode('utf-8'))
        )
        print("Successfully connected to Kafka!")
        break
    except NoBrokersAvailable:
        print("Kafka is still booting... retrying in 5 seconds.")
        time.sleep(5)

print("🌐 Main Dispatcher Online. Listening for User Ride Requests...\n")

# 5. Core Event Loop
for message in request_consumer:
    request = message.value
    user_lat = request['user_latitude']
    user_lon = request['user_longitude']
    
    # Query Redis for nearby drivers (50km radius)
    nearby_drivers_raw = redis_client.geosearch(
        "active_drivers", longitude=user_lon, latitude=user_lat, radius=50, unit='km', withcoord=True
    )
    
    if not nearby_drivers_raw:
        continue

    # Parse Redis data
    formatted_drivers = []
    for driver in nearby_drivers_raw:
        numeric_id = int(driver[0].split("_")[1]) 
        formatted_drivers.append({"id": numeric_id, "lat": driver[1][1], "lon": driver[1][0]})
    
    # Map data into C-compatible memory array
    num_drivers = len(formatted_drivers)
    DriverArray = DriverStruct * num_drivers
    c_drivers = DriverArray()
    
    for i, d in enumerate(formatted_drivers):
        c_drivers[i].id = d['id']
        c_drivers[i].lat = d['lat']
        c_drivers[i].lon = d['lon']

    out_distance = ctypes.c_double(0.0)
    
    # Execute Native C++ Haversine Matchmaker
    best_id = engine.find_best_driver(user_lat, user_lon, c_drivers, num_drivers, ctypes.byref(out_distance))
    
    winning_driver = f"driver_{best_id:03d}"
    print(f"✅ DISPATCHED: {winning_driver} | Distance: {out_distance.value:.2f} km")
    
    # Remove winning driver from availability pool
    redis_client.zrem("active_drivers", winning_driver)
    
    # Retrieve coordinates of the matched driver for the UI
    driver_lat = next(d['lat'] for d in formatted_drivers if d['id'] == best_id)
    driver_lon = next(d['lon'] for d in formatted_drivers if d['id'] == best_id)

    # Push match data to Redis queue for WebSocket broadcast
    match_data = {
        "driver_id": winning_driver,
        "user_lat": user_lat, "user_lon": user_lon,
        "driver_lat": driver_lat, "driver_lon": driver_lon,
        "distance": out_distance.value
    }
    redis_client.rpush("ui_matches", json.dumps(match_data))