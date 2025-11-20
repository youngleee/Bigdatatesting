# TomTom Traffic API Analysis for Traffic vs. Weather

## 1. Overview
The TomTom Traffic API provides real-time traffic data, including:
- **Flow Data:** Speeds and travel times on specific road segments.
- **Incidents:** Jams, roadworks, and accidents.

## 2. Location Matching Compatibility
Can we match this with Brightsky Weather Data (Lat/Lon)?

### A. Coordinate System (HIGH COMPATIBILITY)
- **TomTom:** Uses standard **EPSG:4326 (WGS84)** latitude/longitude coordinates.
- **Brightsky:** Uses standard **WGS84** latitude/longitude.
- **Verdict:** **Directly Compatible.** You can query TomTom for a bounding box (e.g., around Berlin) and Brightsky for the center of that box.

### B. Spatial Granularity
- **TomTom Flow Segment Data:** Returns data for a specific *stretch of road* closest to a given Lat/Lon point.
    - Input: `point=52.52,13.40`
    - Output: "Current speed is 20km/h (vs free-flow 50km/h) on this street segment."
- **Matching Logic:** 
    1. Select a grid of points (e.g., major intersections in Berlin).
    2. Query TomTom for traffic flow at those points.
    3. Query Brightsky for weather at those same points.
    4. Correlate: "At Lat 52.52, heavy rain (Brightsky) matches 15km/h traffic speed (TomTom)."

## 3. Required Endpoints
To build the "Traffic vs. Weather" dataset, we would use:

1.  **Traffic Flow Segment API:**
    `GET https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json?key={YOUR_KEY}&point={LAT},{LON}`
    - Gives `currentSpeed` and `freeFlowSpeed`.
    - Calculate `Traffic Congestion % = 1 - (currentSpeed / freeFlowSpeed)`.

2.  **Brightsky Weather API:**
    `GET https://api.brightsky.dev/current_weather?lat={LAT}&lon={LON}`
    - Gives `precipitation` and `condition`.

## 4. Feasibility & Risks
- **API Key:** TomTom requires an API key (Free tier: ~2,500 transactions/day).
- **Rate Limits:** High volume polling needed for "live" comparison.
- **Data alignment:** Traffic reacts *instantly* to rain, but weather data might update hourly. Best to use "Current Weather" (real-time) endpoint from Brightsky.

## 5. Proposed Data Structure
| Timestamp | Lat | Lon | Rain (mm) | Traffic Speed (km/h) | Congestion Level |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 14:00 | 52.52 | 13.40 | 2.5 | 15 | High (Red) |
| 14:00 | 52.51 | 13.39 | 0.0 | 45 | Low (Green) |

## Conclusion
Yes, this is highly compatible and feasible. The shared use of WGS84 coordinates makes mapping trivial.

