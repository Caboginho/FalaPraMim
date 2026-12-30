from __future__ import annotations

import json
import math
from dataclasses import dataclass
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from app.core.config import get_settings
from app.models.business import Business


@dataclass(frozen=True)
class DeliveryQuote:
    distance_km: float
    fee_cents: int
    eta_minutes: int
    route_geometry: list[list[float]]
    routing_source: str


def calculate_delivery_quote(
    business: Business, destination_latitude: float, destination_longitude: float
) -> DeliveryQuote:
    if business.latitude is None or business.longitude is None:
        raise ValueError(
            "O negócio precisa cadastrar sua localização para cotar entrega"
        )

    route = _routed_distance(
        business.longitude,
        business.latitude,
        destination_longitude,
        destination_latitude,
    )
    if route is None:
        air_distance = _haversine_km(
            business.latitude,
            business.longitude,
            destination_latitude,
            destination_longitude,
        )
        distance_km = air_distance * business.delivery_road_factor
        minutes = distance_km / max(1.0, business.delivery_average_speed_kmh) * 60
        geometry = [
            [business.longitude, business.latitude],
            [destination_longitude, destination_latitude],
        ]
        source = "estimativa_geografica"
    else:
        distance_km, duration_seconds, geometry = route
        minutes = duration_seconds / 60
        source = "provedor_rota"

    distance_km = round(distance_km, 2)
    fee_cents = business.delivery_base_cents + math.ceil(
        distance_km * business.delivery_per_km_cents
    )
    return DeliveryQuote(
        distance_km=distance_km,
        fee_cents=fee_cents,
        eta_minutes=max(1, math.ceil(minutes + 5)),
        route_geometry=geometry,
        routing_source=source,
    )


def _routed_distance(
    origin_longitude: float,
    origin_latitude: float,
    destination_longitude: float,
    destination_latitude: float,
) -> tuple[float, float, list[list[float]]] | None:
    base_url = get_settings().routing_base_url.strip().rstrip("/")
    if not base_url:
        return None
    coordinates = (
        f"{origin_longitude},{origin_latitude};"
        f"{destination_longitude},{destination_latitude}"
    )
    route_path = quote(coordinates, safe=",;")
    url = f"{base_url}/{route_path}?overview=full&geometries=geojson&steps=false"
    request = Request(url, headers={"User-Agent": "FalaPraMim/0.1 delivery quote"})
    try:
        with urlopen(request, timeout=3) as response:
            data = json.loads(response.read(1_000_000))
        route = data["routes"][0]
        geometry = route["geometry"]["coordinates"]
        return float(route["distance"]) / 1000, float(route["duration"]), geometry
    except (
        OSError,
        URLError,
        KeyError,
        IndexError,
        TypeError,
        ValueError,
        json.JSONDecodeError,
    ):
        return None


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_radius_km = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    value = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return earth_radius_km * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))
