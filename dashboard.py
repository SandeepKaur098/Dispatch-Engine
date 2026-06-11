import asyncio
import redis
import json
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
import uvicorn

app = FastAPI()
redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

CITY_CENTER_LAT = 30.36
CITY_CENTER_LON = 76.37

# Set default speed on startup
redis_client.set("sim_speed", 1)

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Dispatch Command Center</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <style>
        body { margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; display: flex; height: 100vh; background: #000; overflow: hidden; }
        #map { flex: 1; height: 100vh; }
        .leaflet-marker-icon { transition: transform 0.5s linear !important; }
        
        /* Interactive Control Panel */
        #control-panel { position: absolute; top: 20px; left: 50%; transform: translateX(-50%); z-index: 1000; background: rgba(17, 17, 17, 0.95); border: 2px solid #333; padding: 15px 30px; border-radius: 30px; color: white; display: flex; align-items: center; gap: 15px; box-shadow: 0 4px 15px rgba(0,0,0,0.5); backdrop-filter: blur(5px); }
        input[type=range] { accent-color: #00ffcc; width: 200px; cursor: pointer; }
        .panel-label { font-size: 12px; font-weight: bold; color: #aaa; letter-spacing: 1px; }
        
        #sidebar { width: 350px; background-color: #111; color: white; display: flex; flex-direction: column; border-left: 2px solid #333; }
        .sidebar-header { padding: 15px; background: #1a1a1a; border-bottom: 2px solid #333; text-align: center; font-weight: bold; font-size: 18px; letter-spacing: 1px;}
        .feed-container { flex: 1; display: flex; flex-direction: column; overflow: hidden; border-bottom: 2px solid #333; }
        .feed-title { padding: 10px; background: #222; font-size: 12px; text-transform: uppercase; color: #aaa; font-weight: bold; letter-spacing: 1px; }
        .feed-log { flex: 1; padding: 10px; overflow-y: auto; font-family: 'Courier New', Courier, monospace; font-size: 11px; display: flex; flex-direction: column; }
        .log-entry { margin-bottom: 5px; padding-bottom: 5px; border-bottom: 1px solid #222; line-height: 1.4; animation: fadeIn 0.3s ease-in; }
        .log-kafka { color: #00ffcc; }
        .log-engine { color: #ff3366; }
        @keyframes fadeIn { from { opacity: 0; transform: translateX(-10px); } to { opacity: 1; transform: translateX(0); } }
        
        /* Pulse Animation for Search Radius */
        .search-radius { animation: pulseRadius 0.5s ease-out forwards; }
        @keyframes pulseRadius { 0% { opacity: 0; transform: scale(0); } 100% { opacity: 0.15; transform: scale(1); } }
    </style>
</head>
<body>
    <div id="control-panel">
        <span class="panel-label">TRAFFIC VOLUME</span>
        <input type="range" id="speedSlider" min="0" max="10" value="1" oninput="updateSpeed(this.value)">
        <span id="speedVal" style="color: #00ffcc; font-weight: bold; font-size: 16px; width: 20px; text-align: right;">1</span>
        <span class="panel-label">REQ/SEC</span>
    </div>

    <div id="map"></div>
    
    <div id="sidebar">
        <div class="sidebar-header">📡 DATA PIPELINE</div>
        <div class="feed-container">
            <div class="feed-title">🟢 Kafka Ingestion Stream (Requests)</div>
            <div class="feed-log" id="kafka-log"></div>
        </div>
        <div class="feed-container">
            <div class="feed-title">🔴 C++ Engine Output (Dispatches)</div>
            <div class="feed-log" id="engine-log"></div>
        </div>
    </div>
    
    <script>
        function updateSpeed(val) {
            document.getElementById('speedVal').innerText = val;
            fetch('/set_speed/' + val); // Push new speed to FastAPI backend
        }

        var map = L.map('map').setView([30.36, 76.37], 13);
        L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
            attribution: 'Radar Data',
            maxZoom: 19
        }).addTo(map);

        var driverMarkers = {};
        var carIcon = L.divIcon({
            className: 'custom-div-icon',
            html: "<div style='background-color:#0044ff; height:12px; width:12px; border-radius:50%; box-shadow: 0 0 8px #0044ff; border: 2px solid white;'></div>",
            iconSize: [14, 14], iconAnchor: [7, 7]
        });
        var userIcon = L.divIcon({
            className: 'custom-user-icon',
            html: "<div style='background-color:#ff0055; height:10px; width:10px; border-radius:50%; box-shadow: 0 0 10px #ff0055;'></div>",
            iconSize: [10, 10], iconAnchor: [5, 5]
        });

        function addLog(elementId, text, className) {
            var logDiv = document.getElementById(elementId);
            var entry = document.createElement("div");
            entry.className = "log-entry " + className;
            entry.innerText = text;
            logDiv.prepend(entry);
            if (logDiv.children.length > 20) { logDiv.removeChild(logDiv.lastChild); }
        }

        var ws = new WebSocket("ws://localhost:8000/ws");
        ws.onopen = function() { addLog("kafka-log", "System Online. Listening...", "log-kafka"); };

        ws.onmessage = function(event) {
            var data = JSON.parse(event.data);
            
            // 1. Update Drivers
            var currentDriverIds = new Set();
            data.drivers.forEach(function(driver) {
                currentDriverIds.add(driver.id);
                if (driverMarkers[driver.id]) {
                    driverMarkers[driver.id].setLatLng([driver.lat, driver.lon]);
                } else {
                    driverMarkers[driver.id] = L.marker([driver.lat, driver.lon], {icon: carIcon}).addTo(map);
                }
            });

            for (var existingId in driverMarkers) {
                if (!currentDriverIds.has(existingId)) {
                    map.removeLayer(driverMarkers[existingId]);
                    delete driverMarkers[existingId];
                }
            }

            // 2. Add Request Logs
            data.requests.forEach(function(req) {
                addLog("kafka-log", "📥 " + req, "log-kafka");
            });

            // 3. Process Engine Matches & Visualize Haversine Math
            data.matches.forEach(function(match) {
                addLog("engine-log", "⚡ DISPATCHED: " + match.driver_id + " | Dist: " + match.distance.toFixed(2) + "km", "log-engine");
                
                var userDot = L.marker([match.user_lat, match.user_lon], {icon: userIcon}).addTo(map);
                
                // VISUAL PROOF: Draw the exact radius calculated by C++ to prove no other driver is closer
                var exactRadiusMeters = match.distance * 1000;
                var radiusCircle = L.circle([match.user_lat, match.user_lon], {
                    color: '#00ffcc',
                    fillColor: '#00ffcc',
                    fillOpacity: 0.15,
                    weight: 1,
                    radius: exactRadiusMeters,
                    className: 'search-radius'
                }).addTo(map);

                // Draw the connection line
                var line = L.polyline([
                    [match.driver_lat, match.driver_lon], 
                    [match.user_lat, match.user_lon]
                ], {color: '#ff0055', dashArray: '5, 5', weight: 2}).addTo(map);
                
                // Clean up visuals after 2.5 seconds
                setTimeout(function() {
                    map.removeLayer(userDot);
                    map.removeLayer(line);
                    map.removeLayer(radiusCircle);
                }, 2500);
            });
        };
    </script>
</body>
</html>
"""

# New API Endpoint to handle slider changes
@app.get("/set_speed/{speed}")
async def set_speed(speed: int):
    redis_client.set("sim_speed", speed)
    return {"status": "success", "speed": speed}

@app.get("/")
async def get_dashboard():
    return HTMLResponse(HTML_PAGE)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            drivers_raw = redis_client.geosearch("active_drivers", longitude=CITY_CENTER_LON, latitude=CITY_CENTER_LAT, radius=50, unit='km', withcoord=True)
            payload_drivers = [{"id": d[0], "lon": d[1][0], "lat": d[1][1]} for d in drivers_raw]
            
            payload_requests = []
            while True:
                req = redis_client.lpop("ui_requests")
                if not req: break
                payload_requests.append(req)

            payload_matches = []
            while True:
                match = redis_client.lpop("ui_matches")
                if not match: break
                payload_matches.append(json.loads(match))

            await websocket.send_text(json.dumps({
                "drivers": payload_drivers,
                "requests": payload_requests,
                "matches": payload_matches
            }))
            await asyncio.sleep(0.5)
    except Exception as e:
        pass

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="error")