
from datetime import datetime, timezone
import httpx


class RailData:
    def __init__(self, api_url: str, api_token: str):
        self.api_url = api_url.rstrip("/")
        self.api_token = api_token

    def headers(self):
        if not self.api_token:
            raise RuntimeError(
                "RAIL_API_TOKEN absent. Configure la clé API SNCF."
            )
        return {"Authorization": self.api_token}

    async def request(self, path: str, params=None):
        url = f"{self.api_url}/{path.lstrip('/')}"
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                url, headers=self.headers(), params=params
            )
            response.raise_for_status()
            return response.json()

    async def search_stations(self, query: str):
        data = await self.request(
            "coverage/sncf/places",
            {"q": query, "type[]": "stop_area"}
        )

        results = []
        for place in data.get("places", []):
            embedded = place.get("embedded_type")
            if embedded != "stop_area":
                continue

            area = place.get("stop_area", {})
            results.append({
                "id": area.get("id"),
                "name": area.get("name"),
                "label": place.get("name")
            })

        return {"stations": results}

    async def get_board(self, station_id: str, board_type: str, count: int):
        data = await self.request(
            f"coverage/sncf/stop_areas/{station_id}/{board_type}",
            {"count": count}
        )

        rows = []
        collection = data.get(board_type, [])

        for item in collection:
            stop_time = item.get("stop_date_time", {})
            display = item.get("display_informations", {})
            stop_point = item.get("stop_point", {})

            departure = stop_time.get("departure_date_time")
            arrival = stop_time.get("arrival_date_time")
            planned = departure or arrival

            rows.append({
                "time": self.format_time(planned),
                "destination": display.get("direction", "Destination inconnue"),
                "train": display.get("headsign", ""),
                "number": display.get("trip_short_name", ""),
                "mode": display.get("commercial_mode", ""),
                "platform": stop_point.get("platform_code") or "",
                "status": "unknown",
                "delay_minutes": None,
                "cancelled": False
            })

        return {
            "station_id": station_id,
            "board_type": board_type,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "realtime_available": False,
            "source": "SNCF Open Data / Navitia",
            "rows": rows
        }

    @staticmethod
    def format_time(value):
        if not value:
            return "--:--"
        try:
            return datetime.strptime(
                value, "%Y%m%dT%H%M%S"
            ).strftime("%H:%M")
        except ValueError:
            return "--:--"
