"""
pip install twilio requests
"""

import json
import os
import time
import requests
from twilio.rest import Client
from config import ACCOUNT_SID, AUTH_TOKEN, FROM_NUMBER

TEMP_CHANGE_THRESHOLD_F = 5      # degrees F
CHECK_INTERVAL_SECONDS  = 1800   # 30 minutes
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "weather_state.json")

# WMO weather code descriptions (used by Open-Meteo)
WMO = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Icy fog",
    51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Rain showers", 81: "Moderate rain showers", 82: "Heavy rain showers",
    85: "Snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with heavy hail",
}


def send_text(to: str, body: str) -> str:
    client = Client(ACCOUNT_SID, AUTH_TOKEN)
    message = client.messages.create(to=to, from_=FROM_NUMBER, body=body)
    return message.sid


def get_location():
    r = requests.get("https://ipapi.co/json/", timeout=10)
    r.raise_for_status()
    d = r.json()
    return float(d["latitude"]), float(d["longitude"]), d["city"]


def get_weather(lat: float, lon: float) -> dict:
    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,weather_code",
            "temperature_unit": "fahrenheit",
            "timezone": "auto",
        },
        timeout=10,
    )
    r.raise_for_status()
    current = r.json()["current"]
    code = current["weather_code"]
    return {
        "temp_f": round(current["temperature_2m"], 1),
        "code":   code,
        "condition": WMO.get(code, f"Unknown ({code})"),
    }


def load_state() -> dict | None:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return None


def save_state(state: dict):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)


def check_and_alert(to_number: str):
    lat, lon, city = get_location()
    weather = get_weather(lat, lon)
    prev = load_state()

    alerts = []
    if prev:
        temp_diff = weather["temp_f"] - prev["temp_f"]
        if abs(temp_diff) >= TEMP_CHANGE_THRESHOLD_F:
            direction = "up" if temp_diff > 0 else "down"
            alerts.append(
                f"Temp went {direction} {abs(temp_diff):.1f}F "
                f"({prev['temp_f']}F -> {weather['temp_f']}F)"
            )
        if weather["code"] != prev["code"]:
            alerts.append(f"Conditions: {prev['condition']} -> {weather['condition']}")

    if alerts:
        body = f"Weather alert for {city}:\n" + "\n".join(alerts)
        sid = send_text(to_number, body)
        print(f"Alert sent (SID: {sid}):\n{body}")
    else:
        print(f"No change. {city}: {weather['temp_f']}F, {weather['condition']}")

    save_state(weather)


if __name__ == "__main__":
    to_number = input("Your phone number to receive weather alerts (e.g. +12125551234): ").strip()
    print(f"Monitoring weather every {CHECK_INTERVAL_SECONDS // 60} minutes. Press Ctrl+C to stop.\n")

    while True:
        try:
            check_and_alert(to_number)
        except Exception as e:
            print(f"Error: {e}")
        time.sleep(CHECK_INTERVAL_SECONDS)
