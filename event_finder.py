# event_finder.py
import os
import requests
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Read token from environment variable
TOKEN = os.getenv("EVENTBRITE_TOKEN")

def test_authentication():
    """Test if the private token works"""
    print("🔐 Testing authentication...")
    headers = {"Authorization": f"Bearer {TOKEN}"}
    url = "https://www.eventbriteapi.com/v3/users/me/"

    try:
        response = requests.get(url, headers=headers)
        print(f"Status Code: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print("✅ Authentication SUCCESSFUL!")
            print(f"Hello, {data.get('name', 'User')}")
            return True
        else:
            print("❌ Authentication FAILED:")
            print(response.text)
            return False

    except Exception as e:
        print(f"❌ Request error: {e}")
        return False


def find_events(city="San Francisco", query="technology"):
    """Find public live events from Eventbrite"""
    print(f"\n🔍 Searching for '{query}' events in {city}...")

    headers = {"Authorization": f"Bearer {TOKEN}"}
    # ✅ Correct API endpoint for public event search
    url = "https://www.eventbriteapi.com/v3/events/search/"

    params = {
        "q": query,
        "location.address": city,
        "sort_by": "date",
        "expand": "venue",
        "page_size": 5
    }

    try:
        response = requests.get(url, headers=headers, params=params)
        print(f"Search Status Code: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            events = data.get("events", [])
            print(f"✅ Found {len(events)} events.\n")

            if not events:
                print("No upcoming events found. Try changing the city or keyword.")
                return

            for event in events:
                name = event["name"]["text"] if event.get("name") else "Untitled Event"
                start = event["start"]["local"] if event.get("start") else "N/A"
                venue_name = event["venue"]["name"] if event.get("venue") else "Unknown Venue"
                url = event.get("url", "No link available")

                print(f"📅 {name}")
                print(f"🏛 Venue: {venue_name}")
                print(f"🕒 Starts: {start}")
                print(f"🔗 {url}\n")

        else:
            print("❌ Search failed:")
            print(response.text)

    except Exception as e:
        print(f"❌ Request error: {e}")



# Run script
if __name__ == "__main__":
    if TOKEN is None:
        print("⚠️  Missing EVENTBRITE_TOKEN in .env file!")
    elif test_authentication():
        find_events()
    else:
        print("\n💡 TROUBLESHOOTING:")
        print("1. Ensure your Private Token is correct and active.")
        print("2. Revoke and regenerate it in your Eventbrite developer dashboard.")
        print("3. Re-run this script after saving the new token.")
