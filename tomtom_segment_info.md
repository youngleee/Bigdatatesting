# TomTom Flow Segment API: Understanding the "Radius" (Segment Length)

## 1. How TomTom Defines the "Spot"
When you query the `flowSegmentData` endpoint with a single coordinate (`52.52, 13.40`), TomTom does NOT return data for a circular radius.

Instead, it "snaps" your coordinate to the **nearest road segment** (a specific stretch of road between two junctions) and returns data for **that entire segment**.

## 2. What Data Do We Get?
The API response actually tells us the geometry of the segment it selected!

*   **`coordinates`**: A list of Lat/Lon points that define the shape of the road segment.
*   **Length:** We can calculate the length of this segment (e.g., 150 meters).
*   **Logic:** If your coordinate is at the start of a 10km highway, TomTom might return a segment that is only 500m long (up to the next exit).

## 3. Addressing Your Concern
**Concern:** "The street could be 10km long and have traffic down the road."
**Reality:** TomTom breaks long streets into many smaller segments (links). The data you get is ONLY for the specific link where your coordinate landed.

## 4. How to Structure the Results (Improved)
To be scientifically accurate, we should record the **Segment Length** or **Geometry** to know exactly "how much" road we are measuring.

### Updated CSV Structure:
| Timestamp | Location Name | Lat (Query) | Lon (Query) | **Matched Lat** | **Matched Lon** | **Segment Length (m)** | Speed | Congestion |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 14:00 | Ku'damm | 52.50 | 13.33 | 52.504 | 13.331 | **215 meters** | 15 | 0.6 |

**Why this helps:**
If we see high congestion, we know it is specifically on this **215m stretch** at the intersection, not necessarily 5km away.

