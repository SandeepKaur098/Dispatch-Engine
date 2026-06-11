import ctypes
import os
import time
import random

# --- 1. SET UP THE C++ FFI BRIDGE ---
class DriverStruct(ctypes.Structure):
    _fields_ = [("id", ctypes.c_int), ("lat", ctypes.c_double), ("lon", ctypes.c_double)]

dll_path = os.path.join(os.path.dirname(__file__), "engine.dll")
engine = ctypes.CDLL(dll_path)
engine.find_best_driver.argtypes = [
    ctypes.c_double, ctypes.c_double, ctypes.POINTER(DriverStruct), 
    ctypes.c_int, ctypes.POINTER(ctypes.c_double)
]
engine.find_best_driver.restype = ctypes.c_int

print("🚀Initiating High-Concurrency Backend Stress Test...\n")

# --- 2. GENERATE MASSIVE LOAD (10,000 Active Drivers) ---
NUM_DRIVERS = 10000
print(f"📦 Loading {NUM_DRIVERS:,} simulated drivers into C-compatible memory array...")
DriverArray = DriverStruct * NUM_DRIVERS
c_drivers = DriverArray()

# Scatter 10k drivers randomly around the city
for i in range(NUM_DRIVERS):
    c_drivers[i].id = i
    c_drivers[i].lat = 30.36 + random.uniform(-0.1, 0.1)
    c_drivers[i].lon = 76.37 + random.uniform(-0.1, 0.1)

# --- 3. GENERATE MASSIVE TRAFFIC (10,000 Ride Requests) ---
NUM_REQUESTS = 10000
requests = [(30.36 + random.uniform(-0.05, 0.05), 76.37 + random.uniform(-0.05, 0.05)) for _ in range(NUM_REQUESTS)]

out_distance = ctypes.c_double(0.0)

print(f"🔥 Blasting Native C++ Engine with {NUM_REQUESTS:,} complex spatial queries...")

# --- 4. START THE CLOCK ---
start_time = time.perf_counter()

# Execute 10,000 sequential matches against the pool of 10,000 drivers
# (This means the C++ engine is doing 100,000,000 Haversine calculations total!)
for req_lat, req_lon in requests:
    engine.find_best_driver(req_lat, req_lon, c_drivers, NUM_DRIVERS, ctypes.byref(out_distance))

# --- 5. STOP THE CLOCK ---
end_time = time.perf_counter()

# --- Calculate Metrics ---
total_time = end_time - start_time
requests_per_second = NUM_REQUESTS / total_time
avg_latency_ms = (total_time / NUM_REQUESTS) * 1000

print("\n" + "="*50)
print("C++ ENGINE STRESS TEST RESULTS")
print("="*50)
print(f"Pool Size:            {NUM_DRIVERS:,} Drivers")
print(f"Matches Calculated:   {NUM_REQUESTS:,} Requests")
print(f"Total Time Taken:     {total_time:.4f} seconds")
print(f"Throughput:           {requests_per_second:,.0f} matches / second")
print(f"Latency per Match:    {avg_latency_ms:.4f} milliseconds")
print("="*50)