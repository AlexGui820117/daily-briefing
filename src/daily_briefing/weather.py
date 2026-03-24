"""Weather API integration using QWeather (和风天气)."""

import asyncio
from dataclasses import dataclass

import httpx

from .config import settings


@dataclass
class WeatherInfo:
    """Weather information for a location."""

    location: str
    temp_min: int
    temp_max: int
    condition: str
    condition_icon: str
    humidity: int | None = None
    wind_direction: str | None = None
    wind_scale: str | None = None


# Weather condition to icon mapping
WEATHER_ICONS = {
    "晴": "☀️",
    "多云": "⛅",
    "阴": "☁️",
    "小雨": "🌧️",
    "中雨": "🌧️",
    "大雨": "🌧️",
    "暴雨": "⛈️",
    "雷阵雨": "⛈️",
    "小雪": "🌨️",
    "中雪": "🌨️",
    "大雪": "❄️",
    "暴雪": "❄️",
    "雨夹雪": "🌨️",
    "雾": "🌫️",
    "霾": "🌫️",
    "沙尘暴": "🌪️",
    "浮尘": "🌫️",
}


class WeatherClient:
    """Weather API client using QWeather."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.qweather_api_key
        self.base_url = settings.qweather_base_url

    async def get_weather(self, location: str) -> WeatherInfo | None:
        """
        Get weather information for a location.

        Args:
            location: Location name in Chinese (e.g., "北京")

        Returns:
            WeatherInfo object or None if API key not configured.
        """
        if not self.api_key:
            return None

        async with httpx.AsyncClient() as client:
            try:
                # First, get location ID
                location_id = await self._get_location_id(client, location)
                if not location_id:
                    return None

                # Get weather forecast (3-day)
                response = await client.get(
                    f"{self.base_url}/weather/3d",
                    params={
                        "location": location_id,
                        "key": self.api_key,
                    },
                    timeout=10.0,
                )
                response.raise_for_status()
                data = response.json()

                if data.get("code") != "200":
                    return None

                # Get today's weather (first item in forecast)
                today = data["daily"][0]
                condition = today["textDay"]

                return WeatherInfo(
                    location=location,
                    temp_min=int(today["tempMin"]),
                    temp_max=int(today["tempMax"]),
                    condition=condition,
                    condition_icon=WEATHER_ICONS.get(condition, "🌤️"),
                    humidity=int(today["humidity"]) if today.get("humidity") else None,
                    wind_direction=today.get("windDirDay"),
                    wind_scale=today.get("windScaleDay"),
                )

            except Exception:
                return None

    async def _get_location_id(self, client: httpx.AsyncClient, location: str) -> str | None:
        """Get QWeather location ID for a location name."""
        try:
            response = await client.get(
                f"{self.base_url}/geo/lookup",
                params={
                    "location": location,
                    "key": self.api_key,
                },
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()

            if data.get("code") != "200" or not data.get("location"):
                return None

            return data["location"][0]["id"]

        except Exception:
            return None


# Mock weather data for testing without API key
def get_mock_weather(location: str) -> WeatherInfo:
    """Get mock weather data for testing."""
    return WeatherInfo(
        location=location,
        temp_min=12,
        temp_max=18,
        condition="多云",
        condition_icon="⛅",
        humidity=65,
        wind_direction="东南",
        wind_scale="3级",
    )


async def get_weather_for_locations(locations: list[str]) -> dict[str, WeatherInfo | None]:
    """
    Get weather for multiple locations concurrently.

    Args:
        locations: List of location names.

    Returns:
        Dictionary mapping location names to weather info.
    """
    if not settings.qweather_api_key:
        # Return mock data if no API key
        return {loc: get_mock_weather(loc) for loc in locations}

    client = WeatherClient()
    tasks = [client.get_weather(loc) for loc in locations]
    results = await asyncio.gather(*tasks)

    return dict(zip(locations, results))


def format_weather(weather: WeatherInfo) -> str:
    """
    Format weather info for display.

    Args:
        weather: Weather information.

    Returns:
        Formatted string like "12°C - 18°C, 多云转晴"
    """
    parts = [f"{weather.temp_min}°C - {weather.temp_max}°C, {weather.condition}"]
    if weather.wind_direction and weather.wind_scale:
        parts.append(f", {weather.wind_direction}{weather.wind_scale}")
    return "".join(parts)
