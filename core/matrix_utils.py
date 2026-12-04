import os
import time
import requests
import numpy as np
import googlemaps
from dotenv import load_dotenv
from core.haversine import haversine_distance

NOMINATIM_HEADERS = {
    "User-Agent": "aco-kampus-ring-isubu-student-project/1.0"
}


def get_api_key():
    """API anahtarını önce .env dosyasından, yoksa Streamlit secrets'tan okur."""
    load_dotenv()
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")

    if not api_key:
        try:
            import streamlit as st
            api_key = st.secrets.get("GOOGLE_MAPS_API_KEY")
        except Exception:
            api_key = None

    return api_key


def _geocode_with_google(stops, api_key):
    gmaps = googlemaps.Client(key=api_key)
    results = []

    for stop in stops:
        geocode_res = gmaps.geocode(stop["address"])
        if not geocode_res:
            raise ValueError(f"Google koordinat bulamadı: {stop['address']}")

        location = geocode_res[0]["geometry"]["location"]
        results.append({
            "name": stop["name"],
            "address": geocode_res[0]["formatted_address"],
            "lat": location["lat"],
            "lng": location["lng"],
        })

    return results


def _nominatim_lookup(query):
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": query, "format": "json", "limit": 1}
    response = requests.get(url, params=params, headers=NOMINATIM_HEADERS, timeout=15)
    response.raise_for_status()
    data = response.json()
    if data:
        return float(data[0]["lat"]), float(data[0]["lon"]), data[0].get("display_name", query)
    return None


def _geocode_with_nominatim(stops):
    results = []
    # Nominatim'de bulunamayan yerel bina adları için ISUBÜ Çünür Kampüsü yedek merkezi
    base_lat, base_lng = 37.8315, 30.5260

    for idx, stop in enumerate(stops):
        if "lat" in stop and "lng" in stop:
            results.append({
                "name": stop["name"],
                "address": stop.get("address", stop["name"]),
                "lat": float(stop["lat"]),
                "lng": float(stop["lng"]),
            })
            continue

        found = None
        queries = [
            stop["address"],
            f"{stop['name']}, Isparta, Türkiye",
        ]

        for q in queries:
            try:
                found = _nominatim_lookup(q)
                time.sleep(1.0)
                if found:
                    break
            except Exception:
                continue

        if found:
            lat, lng, formatted = found
            results.append({
                "name": stop["name"],
                "address": formatted,
                "lat": lat,
                "lng": lng,
            })
        else:
            # Hiçbir sorguda bulunamazsa kampüs içinde üst üste binmeyen yedek koordinat ata
            offset = (idx + 1) * 0.0012
            results.append({
                "name": stop["name"],
                "address": stop["address"],
                "lat": base_lat + (offset if idx % 2 == 0 else -offset * 0.6),
                "lng": base_lng + (offset * 0.8 if idx % 3 == 0 else -offset * 0.5),
            })

    return results


def fetch_coordinates(stops):
    """Önce Google Geocoding API dener, erişilemezse OpenStreetMap Nominatim'e geçer."""
    api_key = get_api_key()
    if api_key:
        try:
            return _geocode_with_google(stops, api_key)
        except Exception as exc:
            print(f"[Hibrit Mod] Google Geocoding kullanılamadı ({exc}). Nominatim'e geçiliyor...")

    return _geocode_with_nominatim(stops)


def _matrix_with_google_routes(stop_coords, api_key):
    n = len(stop_coords)
    coords = [(s["lat"], s["lng"]) for s in stop_coords]
    distance_matrix = np.zeros((n, n), dtype=float)
    duration_matrix = np.zeros((n, n), dtype=float)

    waypoints = [
        {
            "waypoint": {
                "location": {
                    "latLng": {"latitude": s["lat"], "longitude": s["lng"]}
                }
            }
        }
        for s in stop_coords
    ]

    url = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "originIndex,destinationIndex,status,condition,distanceMeters,duration",
    }
    payload = {
        "origins": waypoints,
        "destinations": waypoints,
        "travelMode": "DRIVE",
    }

    response = requests.post(url, json=payload, headers=headers, timeout=25)
    if response.status_code != 200:
        raise RuntimeError(f"Routes API hatası ({response.status_code}): {response.text}")

    elements = response.json()
    filled = set()

    for elem in elements:
        i = elem.get("originIndex", 0)
        j = elem.get("destinationIndex", 0)
        filled.add((i, j))

        if i == j:
            continue

        if elem.get("condition") == "ROUTE_EXISTS" and "distanceMeters" in elem:
            dist_km = elem["distanceMeters"] / 1000.0
            dur_min = float(elem.get("duration", "0s").rstrip("s")) / 60.0
            distance_matrix[i][j] = max(dist_km, 0.05)
            duration_matrix[i][j] = max(dur_min, 0.1)
        else:
            fallback_km = max(haversine_distance(coords[i], coords[j]), 0.05)
            distance_matrix[i][j] = fallback_km
            duration_matrix[i][j] = (fallback_km / 30.0) * 60.0

    for i in range(n):
        for j in range(n):
            if i != j and (i, j) not in filled:
                fallback_km = max(haversine_distance(coords[i], coords[j]), 0.05)
                distance_matrix[i][j] = fallback_km
                duration_matrix[i][j] = (fallback_km / 30.0) * 60.0

    return distance_matrix, duration_matrix


def _matrix_with_osrm(stop_coords):
    """OSRM public API ile gerçek araç sürüş mesafesi (km) ve süresi (dk) matrisi üretir."""
    n = len(stop_coords)
    coords = [(s["lat"], s["lng"]) for s in stop_coords]
    coord_str = ";".join(f"{s['lng']},{s['lat']}" for s in stop_coords)

    url = f"https://router.project-osrm.org/table/v1/driving/{coord_str}"
    params = {"annotations": "distance,duration"}
    response = requests.get(url, params=params, headers=NOMINATIM_HEADERS, timeout=25)
    response.raise_for_status()
    data = response.json()

    if data.get("code") != "Ok":
        raise RuntimeError(f"OSRM hatası: {data.get('message', 'Bilinmeyen hata')}")

    raw_distances = data["distances"]
    raw_durations = data["durations"]

    distance_matrix = np.zeros((n, n), dtype=float)
    duration_matrix = np.zeros((n, n), dtype=float)

    for i in range(n):
        for j in range(n):
            if i == j:
                continue

            d_m = raw_distances[i][j]
            t_s = raw_durations[i][j]

            if d_m is not None and t_s is not None and d_m > 0:
                distance_matrix[i][j] = max(d_m / 1000.0, 0.05)
                duration_matrix[i][j] = max(t_s / 60.0, 0.1)
            else:
                fallback_km = max(haversine_distance(coords[i], coords[j]), 0.05)
                distance_matrix[i][j] = fallback_km
                duration_matrix[i][j] = (fallback_km / 30.0) * 60.0

    return distance_matrix, duration_matrix


def _matrix_with_haversine(stop_coords):
    n = len(stop_coords)
    coords = [(s["lat"], s["lng"]) for s in stop_coords]
    distance_matrix = np.zeros((n, n), dtype=float)
    duration_matrix = np.zeros((n, n), dtype=float)

    for i in range(n):
        for j in range(n):
            if i != j:
                dist_km = max(haversine_distance(coords[i], coords[j]) * 1.25, 0.05)
                distance_matrix[i][j] = dist_km
                duration_matrix[i][j] = (dist_km / 30.0) * 60.0

    return distance_matrix, duration_matrix


def build_distance_matrix(stop_coords):
    """Önce Google Routes API, hata verirse OSRM, ona da erişilemezse Haversine kullanır."""
    api_key = get_api_key()
    if api_key:
        try:
            return _matrix_with_google_routes(stop_coords, api_key)
        except Exception as exc:
            print(f"[Hibrit Mod] Google Routes API kullanılamadı ({exc}). OSRM'ye geçiliyor...")

    try:
        return _matrix_with_osrm(stop_coords)
    except Exception as exc:
        print(f"[Hibrit Mod] OSRM kullanılamadı ({exc}). Haversine yedeğine geçiliyor...")
        return _matrix_with_haversine(stop_coords)