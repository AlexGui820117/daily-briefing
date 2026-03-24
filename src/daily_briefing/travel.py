"""Travel time estimation using OSRM."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta

import httpx

from .config import settings


@dataclass
class Coordinates:
    """Geographic coordinates."""

    lat: float
    lon: float


@dataclass
class TravelTime:
    """Travel time between two locations."""

    origin: str
    destination: str
    duration_minutes: int
    distance_km: float
    route_url: str | None = None


class GeocodingClient:
    """Nominatim geocoding client."""

    def __init__(self):
        self.base_url = settings.nominatim_base_url
        self._cache: dict[str, Coordinates] = {}

    async def geocode(self, address: str) -> Coordinates | None:
        """
        Get coordinates for an address.

        Args:
            address: Address or location name.

        Returns:
            Coordinates or None if not found.
        """
        # Check cache first
        if address in self._cache:
            return self._cache[address]

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.base_url}/search",
                    params={
                        "q": address,
                        "format": "json",
                        "limit": 1,
                    },
                    headers={"User-Agent": "daily-briefing/0.1.0"},
                    timeout=10.0,
                )
                response.raise_for_status()
                data = response.json()

                if not data:
                    return None

                coords = Coordinates(
                    lat=float(data[0]["lat"]),
                    lon=float(data[0]["lon"]),
                )
                self._cache[address] = coords
                return coords

            except Exception:
                return None


class TravelClient:
    """OSRM travel time client."""

    def __init__(self):
        self.base_url = settings.osrm_base_url
        self.geocoding = GeocodingClient()

    async def get_travel_time(
        self,
        origin: str,
        destination: str,
    ) -> TravelTime | None:
        """
        Get travel time between two addresses.

        Args:
            origin: Origin address.
            destination: Destination address.

        Returns:
            TravelTime or None if unable to calculate.
        """
        # Skip online meeting locations
        if self._is_online_location(origin) or self._is_online_location(destination):
            return None

        # Geocode both locations
        origin_coords, dest_coords = await asyncio.gather(
            self.geocoding.geocode(origin),
            self.geocoding.geocode(destination),
        )

        if not origin_coords or not dest_coords:
            return None

        async with httpx.AsyncClient() as client:
            try:
                # OSRM expects coordinates as lon,lat
                coords_str = (
                    f"{origin_coords.lon},{origin_coords.lat};"
                    f"{dest_coords.lon},{dest_coords.lat}"
                )
                response = await client.get(
                    f"{self.base_url}/route/v1/driving/{coords_str}",
                    params={
                        "overview": "false",
                    },
                    timeout=10.0,
                )
                response.raise_for_status()
                data = response.json()

                if data.get("code") != "Ok" or not data.get("routes"):
                    return None

                route = data["routes"][0]
                duration_seconds = route["duration"]
                distance_meters = route["distance"]

                return TravelTime(
                    origin=origin,
                    destination=destination,
                    duration_minutes=round(duration_seconds / 60),
                    distance_km=round(distance_meters / 1000, 1),
                )

            except Exception:
                return None

    def _is_online_location(self, location: str) -> bool:
        """Check if location is an online meeting."""
        if not location:
            return False
        online_keywords = [
            "腾讯会议", "Zoom", "Teams", "线上", "在线", "视频",
            "电话", "语音", "远程", "网络", "WebEx", "钉钉", "飞书",
        ]
        return any(kw in location for kw in online_keywords)


def format_travel_time(travel: TravelTime) -> str:
    """
    Format travel time for display.

    Args:
        travel: Travel time information.

    Returns:
        Formatted string like "约25分钟 (3.5公里)"
    """
    if travel.duration_minutes < 60:
        return f"约{travel.duration_minutes}分钟 ({travel.distance_km}公里)"
    else:
        hours = travel.duration_minutes // 60
        mins = travel.duration_minutes % 60
        return f"约{hours}小时{mins}分钟 ({travel.distance_km}公里)"


def suggest_departure_time(
    travel: TravelTime,
    arrival_time: datetime,
    buffer_minutes: int = 10,
) -> datetime:
    """
    Suggest departure time based on travel time and arrival time.

    Args:
        travel: Travel time information.
        arrival_time: Target arrival time.
        buffer_minutes: Buffer time before arrival.

    Returns:
        Suggested departure time.
    """
    return arrival_time - timedelta(minutes=travel.duration_minutes + buffer_minutes)
