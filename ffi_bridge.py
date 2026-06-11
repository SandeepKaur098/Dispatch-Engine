import ctypes
import os

# 1. Define the Python class that perfectly mimics the C++ struct memory layout
class DriverStruct(ctypes.Structure):
    _fields_ = [
        ("id", ctypes.c_int),
        ("lat", ctypes.c_double),
        ("lon", ctypes.c_double)
    ]

# 2. Load the compiled C++ Engine DLL into Python's memory
dll_path = os.path.join(os.path.dirname(__file__), "engine.dll")
engine = ctypes.CDLL(dll_path)

# 3. Enforce strict Type Checking (Crucial for preventing memory crashes)
# This maps our Python variables to the C++ function parameters
engine.find_best_driver.argtypes = [
    ctypes.c_double,                    # user_lat
    ctypes.c_double,                    # user_lon
    ctypes.POINTER(DriverStruct),       # driver array pointer
    ctypes.c_int,                       # num_drivers
    ctypes.POINTER(ctypes.c_double)     # out_distance pointer
]
engine.find_best_driver.restype = ctypes.c_int  # Returns the winning driver ID

def get_best_match(user_lat, user_lon, drivers_list):
    """
    Python wrapper that formats data, calls the C++ DLL, and returns the result.
    """
    num_drivers = len(drivers_list)
    if num_drivers == 0:
        return None, None

    # Instantiate a C-compatible array in memory
    DriverArray = DriverStruct * num_drivers
    c_drivers = DriverArray()

    # Populate the C-array with our Python data
    for i, d in enumerate(drivers_list):
        c_drivers[i].id = d['id']
        c_drivers[i].lat = d['lat']
        c_drivers[i].lon = d['lon']

    # Create a C-double to catch the distance output
    out_distance = ctypes.c_double(0.0)

    # 4. EXECUTE C++ CORE natively (Zero JSON serialization overhead)
    best_id = engine.find_best_driver(
        user_lat, 
        user_lon, 
        c_drivers, 
        num_drivers, 
        ctypes.byref(out_distance)
    )

    return best_id, out_distance.value

# --- Standalone Test Execution ---
if __name__ == "__main__":
    # Mock data to test the FFI bridge
    # In the final step, this will be dynamically populated from Redis
    mock_user_lat = 30.3600
    mock_user_lon = 76.3700
    
    mock_drivers = [
        {"id": 12, "lat": 30.3550, "lon": 76.3680},
        {"id": 34, "lat": 30.3610, "lon": 76.3710}, # This is the closest geographically
        {"id": 88, "lat": 30.3690, "lon": 76.3800}
    ]
    
    print("🚀 FFI Bridge Initialized. Executing Native C++ Memory Call...")
    winning_id, distance = get_best_match(mock_user_lat, mock_user_lon, mock_drivers)
    
    # Format the ID back to our standard system string format
    formatted_driver_id = f"driver_{winning_id:03d}"
    print(f"✅ Match Found in C++ Engine!")
    print(f"   Target Assigned: {formatted_driver_id} | Distance: {distance:.2f} km")