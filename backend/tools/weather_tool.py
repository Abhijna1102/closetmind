from datetime import datetime

import requests

from backend.config import settings


def _fallback_weather(city: str) -> dict:
    month = datetime.now().month
    if month in (3, 4, 5, 6):
        return {
            "city": city,
            "temperature_c": 33,
            "condition": "hot",
            "recommendation": "Prefer breathable fabrics and lighter colors.",
        }
    if month in (7, 8, 9):
        return {
            "city": city,
            "temperature_c": 28,
            "condition": "rainy",
            "recommendation": "Carry waterproof shoes or a layer for sudden showers.",
        }
    return {
        "city": city,
        "temperature_c": 20,
        "condition": "mild",
        "recommendation": "Layer smartly for changing temperatures.",
    }


def get_weather(city: str, country_code: str = "IN") -> dict:
    if not settings.openweather_api_key:
        return _fallback_weather(city)

    try:
        response = requests.get(
            settings.weather_base_url,
            params={"q": f"{city},{country_code}", "appid": settings.openweather_api_key, "units": "metric"},
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()
        condition = payload["weather"][0]["main"].lower()
        temperature = payload["main"]["temp"]
        recommendation = "Balance comfort and practicality."
        if temperature >= 30:
            recommendation = "Prefer breathable fabrics and lighter colors."
        elif "rain" in condition:
            recommendation = "Carry waterproof shoes or a quick-dry layer."
        elif temperature <= 15:
            recommendation = "Add a warm outer layer."

        return {
            "city": payload["name"],
            "temperature_c": temperature,
            "condition": condition,
            "recommendation": recommendation,
        }
    except requests.RequestException:
        return _fallback_weather(city)
