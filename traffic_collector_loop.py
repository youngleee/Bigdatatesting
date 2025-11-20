import time
from collect_traffic_weather import collect_traffic_weather_data

def run_loop():
    print("Starting Traffic/Weather Data Collection Loop...")
    print("Press Ctrl+C to stop.")
    print("-" * 40)
    
    try:
        while True:
            collect_traffic_weather_data()
            # Wait 15 minutes before next collection (900 seconds)
            # 15 min is a good balance between granularity and API limits
            print("Waiting 15 minutes...")
            time.sleep(900)
    except KeyboardInterrupt:
        print("\nStopped by user.")

if __name__ == "__main__":
    run_loop()

