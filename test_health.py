import requests
import time

def check_health():
    url = "http://127.0.0.1:8000/health"
    print(f"Checking backend health at {url}...")
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            print("✅ Backend is ONLINE.")
            return True
        else:
            print(f"❌ Backend returned status code: {response.status_code}")
    except Exception as e:
        print(f"❌ Backend is OFFLINE or unreachable: {e}")
    return False

if __name__ == "__main__":
    check_health()
