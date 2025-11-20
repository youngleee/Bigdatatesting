import requests
import csv
import os
import time
from datetime import datetime

# Configuration
TOMTOM_API_KEY = "C9A2Op6bcWPrr2AGEJv6mFpdz3aOftO1"
# List of major intersections/points in Berlin to monitor
# Format: (Name, Lat, Lon)
MONITOR_POINTS = [
    ("Berlin Hbf (Invalidenstr)", 52.5252, 13.3693),
    ("Alexanderplatz", 52.5219, 13.4132),
    ("Potsdamer Platz", 52.5096, 13.3759),
    ("Ku'damm (Zoo)", 52.5046, 13.3325),
    ("Ringbahn (Ostkreuz)", 52.5030, 13.4690)
]

def get_traffic_flow(lat, lon):
    """Fetches traffic flow details for a specific segment from TomTom."""
    # Using Flow Segment Data (absolute) - zoom level 10 is standard for city view
    url = f"https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json?key={TOMTOM_API_KEY}&point={lat},{lon}"
    
    try:
        res = requests.get(url, timeout=10)
        if res.status_code == 200:
            data = res.json()
            flow = data.get('flowSegmentData', {})
            coords = flow.get('coordinates', {}).get('coordinate', [])
            
            # Calculate rough segment length if possible, or count points
            # (Approximation based on number of shape points as proxy for complexity)
            segment_points = len(coords)
            
            return {
                "current_speed": flow.get('currentSpeed'),     # km/h
                "free_flow_speed": flow.get('freeFlowSpeed'),  # km/h
                "confidence": flow.get('confidence'),          # 0.0 - 1.0
                "road_closure": flow.get('roadClosure', False),
                "segment_length_points": segment_points,        # Metadata: Complexity of segment
                "matched_lat": coords[0]['latitude'] if coords else lat,
                "matched_lon": coords[0]['longitude'] if coords else lon
            }
        else:
            print(f"TomTom API Error ({lat},{lon}): {res.status_code}")
            return None
    except Exception as e:
        print(f"Traffic fetch error: {e}")
        return None

def get_current_weather(lat, lon):
    """Fetches current weather conditions from Brightsky."""
    url = f"https://api.brightsky.dev/current_weather?lat={lat}&lon={lon}"
    
    try:
        res = requests.get(url, timeout=10)
        if res.status_code == 200:
            data = res.json()
            weather = data.get('weather', {})
            return {
                "temperature": weather.get('temperature'),
                "precipitation": weather.get('precipitation'), # mm/h (crucial for traffic)
                "condition": weather.get('condition'),
                "wind_speed": weather.get('wind_speed'),
                "visibility": weather.get('visibility')
            }
        else:
            print(f"Brightsky API Error ({lat},{lon}): {res.status_code}")
            return None
    except Exception as e:
        print(f"Weather fetch error: {e}")
        return None

def collect_traffic_weather_data():
    filename = 'traffic_weather_data.csv'
    file_exists = os.path.isfile(filename)
    
    timestamp = datetime.now().isoformat()
    print(f"--- Collecting Data at {timestamp} ---")

    with open(filename, 'a', newline='', encoding='utf-8') as csvfile:
        fieldnames = [
            'timestamp', 'location_name', 'latitude', 'longitude',
            'current_speed_kmh', 'free_flow_speed_kmh', 'congestion_ratio', 'road_closure',
            'temperature', 'precipitation', 'condition', 'visibility', 'wind_speed',
            'matched_lat', 'matched_lon', 'segment_complexity'
        ]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        if not file_exists:
            writer.writeheader()
            
        for name, lat, lon in MONITOR_POINTS:
            traffic = get_traffic_flow(lat, lon)
            weather = get_current_weather(lat, lon)
            
            if traffic and weather:
                # Calculate Congestion Ratio (1.0 = clear, 0.5 = half speed)
                # A lower ratio means MORE traffic.
                # Let's invert it for clarity: 0 = clear, 1.0 = stopped
                if traffic['free_flow_speed'] and traffic['free_flow_speed'] > 0:
                    congestion = 1 - (traffic['current_speed'] / traffic['free_flow_speed'])
                else:
                    congestion = 0

                row = {
                    'timestamp': timestamp,
                    'location_name': name,
                    'latitude': lat,
                    'longitude': lon,
                    # Traffic Data
                    'current_speed_kmh': traffic['current_speed'],
                    'free_flow_speed_kmh': traffic['free_flow_speed'],
                    'congestion_ratio': round(congestion, 2),
                    'road_closure': traffic['road_closure'],
                    'matched_lat': traffic['matched_lat'],
                    'matched_lon': traffic['matched_lon'],
                    'segment_complexity': traffic['segment_length_points'],
                    # Weather Data
                    'temperature': weather.get('temperature'),
                    'precipitation': weather.get('precipitation'),
                    'condition': weather.get('condition'),
                    'visibility': weather.get('visibility'),
                    'wind_speed': weather.get('wind_speed')
                }
                
                writer.writerow(row)
                print(f"Recorded: {name} | Congestion: {row['congestion_ratio']} | Precip: {row['precipitation']}")
            else:
                print(f"Skipped {name} due to API failure.")
            
            # Be nice to APIs
            time.sleep(0.5)

if __name__ == "__main__":
    collect_traffic_weather_data()

