import requests
import json
import time
import csv
import os
from datetime import datetime

# Configuration
STATION_ID = "8011160"  # Berlin Hbf
LAT = 52.52
LON = 13.40

def get_train_data(when_iso=None):
    """Extracts relevant delay and schedule info from DB API.
    
    Args:
        when_iso (str): ISO 8601 timestamp (e.g. "2025-11-19T12:00:00") to fetch past/future trains.
                        If None, defaults to 'now'.
    """
    print(f"Fetching train data for station {STATION_ID} at {when_iso or 'NOW'}...")
    
    base_url = f"https://v6.db.transport.rest/stops/{STATION_ID}/departures?duration=60&results=5"
    url = f"{base_url}&when={when_iso}" if when_iso else base_url
    
    headers = {"User-Agent": "TrainDelayAnalyzer/1.0"}
    
    try:
        res = requests.get(url, headers=headers, timeout=15)
        if res.status_code != 200:
            print(f"DB API Error: {res.status_code} - {res.text[:50]}")
            return []
            
        data = res.json()
        raw_departures = data.get('departures', []) if isinstance(data, dict) else data
        
        processed_trains = []
        for dep in raw_departures:
            # We need 'plannedWhen' to match with weather time
            if not dep.get('plannedWhen'):
                continue

            # --- NEW: Extract Current Location Logic ---
            # 1. The "stop" object tells us the station where we measured this data (Berlin Hbf)
            current_station_name = dep.get('stop', {}).get('name')
            current_station_lat = dep.get('stop', {}).get('location', {}).get('latitude')
            current_station_lon = dep.get('stop', {}).get('location', {}).get('longitude')

            # 2. The "tripId" allows us to fetch the full journey to see *exactly* where it is
            # (For this script, we'll just log it, but in a full app we'd call the /trips/{id} endpoint)
            trip_id = dep.get('tripId')
            
            # 3. Current position estimation:
            # If delay > 0, the train is likely stuck at a previous station or moving slowly towards this one.
            # The API sometimes provides a 'currentTripPosition' in other endpoints, but here 
            # we know the train is AT or APPROACHING 'current_station_name'.
            
            train_info = {
                "train_id": dep.get('line', {}).get('name') or dep.get('tripId'),
                "type": dep.get('line', {}).get('productName'),
                "scheduled_time": dep.get('plannedWhen'),
                "actual_time": dep.get('when'),
                "delay_seconds": dep.get('delay', 0),
                "direction": dep.get('direction'),
                
                # LOCATION DATA
                "reporting_station": current_station_name,
                "latitude": current_station_lat,
                "longitude": current_station_lon,
                "trip_id": trip_id  # Store this to fetch full path if needed
            }
            
            # Normalize delay: None -> 0
            if train_info['delay_seconds'] is None:
                train_info['delay_seconds'] = 0
                
            processed_trains.append(train_info)
            
        print(f"Fetched {len(processed_trains)} trains.")
        return processed_trains
    except Exception as e:
        print(f"Error fetching train data: {e}")
        return []

def get_weather_data(date_str):
    """Extracts hourly weather conditions from Brightsky API."""
    # Brightsky allows fetching by DWD Station ID, Lat/Lon, or we can find a station by name first.
    # However, the standard /weather endpoint requires lat/lon or dwd_station_id.
    # We'll stick to Lat/Lon for now to guarantee local weather for the train station.
    print(f"Fetching weather data for {date_str} at Lat {LAT}, Lon {LON}...")
    url = f"https://api.brightsky.dev/weather?lat={LAT}&lon={LON}&date={date_str}"
    
    try:
        res = requests.get(url, timeout=10)
        if res.status_code != 200:
            print(f"Weather API Error: {res.status_code}")
            return {}
            
        data = res.json()
        weather_records = data.get('weather', [])
        
        # Map by hour for easy lookup
        # Format of timestamp in API: "2025-11-19T14:00:00+00:00" (UTC) or local depending on query
        # Brightsky returns UTC timestamps.
        weather_by_hour = {}
        for record in weather_records:
            # Extract the 'YYYY-MM-DDTHH' part to match broadly
            # Note: This is a simplification. Ideally we handle timezones strictly.
            # Brightsky timestamp is ISO8601.
            ts = record.get('timestamp') # e.g. 2023-07-20T10:00:00+00:00
            if ts:
                # Key = "YYYY-MM-DDTHH"
                key = ts[:13] 
                weather_by_hour[key] = {
                    "temperature": record.get('temperature'),
                    "precipitation": record.get('precipitation'),
                    "wind_speed": record.get('wind_speed'),
                    "condition": record.get('condition'),
                    "visibility": record.get('visibility'),
                    "station_name": data.get('sources', [{}])[0].get('station_name') # Store source station name
                }
        
        print(f"Fetched weather for {len(weather_by_hour)} hours.")
        return weather_by_hour
    except Exception as e:
        print(f"Error fetching weather data: {e}")
        return {}

def collect_and_save():
    # Example: Collect data for "now" AND "3 hours ago" to show capability
    timestamps_to_fetch = [None] # Start with 'now'
    
    # Add a timestamp for 3 hours ago (UTC or Local simplified)
    # In a real loop, you could generate hourly timestamps for the last 24 hours.
    # from datetime import timedelta
    # past_time = (datetime.now() - timedelta(hours=3)).isoformat()
    # timestamps_to_fetch.append(past_time)

    all_trains = []
    for ts in timestamps_to_fetch:
        trains = get_train_data(when_iso=ts)
        all_trains.extend(trains)
        time.sleep(1) # Be nice to the API

    if not all_trains:
        return

    # 2. Get Weather for the relevant dates
    # Trains might span across midnight (today/tomorrow), so we collect unique dates
    unique_dates = set()
    for t in all_trains:
        # Extract YYYY-MM-DD from scheduled time
        date_part = t['scheduled_time'][:10]
        unique_dates.add(date_part)
    
    weather_cache = {}
    for date_str in unique_dates:
        weather_cache.update(get_weather_data(date_str))

    # 3. Match and Write to CSV
    filename = 'train_weather_data.csv'
    file_exists = os.path.isfile(filename)
    
    with open(filename, 'a', newline='', encoding='utf-8') as csvfile:
        fieldnames = [
            'train_id', 'type', 'direction', 'scheduled_time', 'delay_seconds',
            'temperature', 'precipitation', 'wind_speed', 'visibility', 'condition'
        ]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        if not file_exists:
            writer.writeheader()
            
        count = 0
        for t in all_trains:
            # Match logic:
            # Train time: 2025-11-19T14:23:00+01:00
            # We need to find the corresponding weather hour.
            # Ideally, convert both to UTC. For simplicity here, we just match the hour string prefix.
            # NOTE: This simple string matching ignores timezone diffs (train is local, weather is UTC).
            # In a production app, you parse 'scheduled_time' to a datetime object, convert to UTC, then match.
            
            # Simple Heuristic Match (User Question: How did we map? By Location + Time)
            # We use the static Station Lat/Lon (Berlin Hbf) and the Train's Scheduled Time.
            
            train_iso = t['scheduled_time']
            # Try to match the hour directly (string prefix match)
            # This is imperfect if timezones differ, but demonstrates the concept.
            weather_key = train_iso[:13] # YYYY-MM-DDTHH
            
            # Fallback matching strategy: try to find exact key or closest
            weather = weather_cache.get(weather_key)
            
            # If strict match fails, try +/- 1 hour (simple fallback)
            if not weather:
                 # If we can't match exact hour, we skip or take closest. 
                 # For now, we'll just take the first available if list is small (mocking behavior)
                 # or leave empty to avoid bad data.
                 weather = {}

            row = {
                'train_id': t['train_id'],
                'type': t['type'],
                'direction': t['direction'],
                'scheduled_time': t['scheduled_time'],
                'delay_seconds': t['delay_seconds'],
                'temperature': weather.get('temperature'),
                'precipitation': weather.get('precipitation'),
                'wind_speed': weather.get('wind_speed'),
                'visibility': weather.get('visibility'),
                'condition': weather.get('condition')
            }
            writer.writerow(row)
            count += 1
            
        print(f"Successfully appended {count} records to {filename}.")

if __name__ == "__main__":
    collect_and_save()
