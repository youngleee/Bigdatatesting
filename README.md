# Berlin Traffic & Transport Weather Analysis

This project collects real-time and historical data to analyze the impact of weather on:
1.  **Public Transport (Deutsche Bahn):** Train delays departing from Berlin Hbf.
2.  **Road Traffic (TomTom):** Congestion levels at major Berlin intersections.

## Data Sources
*   **Deutsche Bahn API:** `v6.db.transport.rest` (Train delays)
*   **TomTom Traffic API:** `api.tomtom.com` (Road congestion)
*   **Brightsky Weather API:** `api.brightsky.dev` (Precipitation, wind, temp)

## Scripts

### 1. Train Delay Collection
Collects scheduled vs. actual departure times for trains.
```bash
python collect_data.py
```
*   **Output:** `train_weather_data.csv`
*   **Fields:** `train_id`, `delay_seconds`, `temperature`, `precipitation`, etc.

### 2. Road Traffic Collection
Collects live traffic flow data for 5 major Berlin hotspots.
```bash
# Single Run
python collect_traffic_weather.py

# Continuous Loop (Runs every 15 mins)
python traffic_collector_loop.py
```
*   **Output:** `traffic_weather_data.csv`
*   **Fields:** `current_speed_kmh`, `congestion_ratio`, `matched_lat`, `segment_complexity`.

## Setup
1.  Install dependencies:
    ```bash
    pip install requests
    ```
2.  (Optional) Update `TOMTOM_API_KEY` in `collect_traffic_weather.py` if the key expires.

## Analysis Goals
*   Determine if rain > 2mm/h correlates with increased road congestion.
*   Predict train delays based on wind speed and temperature.

