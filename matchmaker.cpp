#include <cmath>
#include <cfloat>

// OS-Detection: Use dllexport on Windows, but nothing on Linux
#ifdef _WIN32
    #define EXPORT __declspec(dllexport)
#else
    #define EXPORT
#endif

// Must match the Python ctypes Structure exactly
struct DriverStruct {
    int id;
    double lat;
    double lon;
};

// Helper function to convert degrees to radians
double to_radians(double degree) {
    const double PI = 3.14159265358979323846;
    return degree * (PI / 180.0);
}

// Core Haversine Math to calculate curved Earth distance in kilometers
double calculate_haversine(double lat1, double lon1, double lat2, double lon2) {
    const double R = 6371.0; // Earth radius in km
    double dLat = to_radians(lat2 - lat1);
    double dLon = to_radians(lon2 - lon1);

    double a = std::sin(dLat / 2.0) * std::sin(dLat / 2.0) +
               std::cos(to_radians(lat1)) * std::cos(to_radians(lat2)) *
               std::sin(dLon / 2.0) * std::sin(dLon / 2.0);
               
    double c = 2.0 * std::atan2(std::sqrt(a), std::sqrt(1.0 - a));
    return R * c;
}

extern "C" {
    // The main entry point for the Python FFI
    EXPORT int find_best_driver(double user_lat, double user_lon, DriverStruct* drivers, int num_drivers, double* out_distance) {
        int best_id = -1;
        double min_dist = DBL_MAX;

        for (int i = 0; i < num_drivers; ++i) {
            double dist = calculate_haversine(user_lat, user_lon, drivers[i].lat, drivers[i].lon);
            if (dist < min_dist) {
                min_dist = dist;
                best_id = drivers[i].id;
            }
        }

        // Return the winning distance by writing to the memory pointer
        if (out_distance != nullptr) {
            *out_distance = min_dist;
        }

        return best_id; // Return the winning Driver ID
    }
}