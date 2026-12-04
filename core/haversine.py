import math


def haversine_distance(coord1, coord2):
    """İki (enlem, boylam) noktası arasındaki kuş uçuşu mesafeyi km cinsinden hesaplar."""
    R = 6371.0  # Dünya'nın yarıçapı (km)

    lat1, lon1 = math.radians(coord1[0]), math.radians(coord1[1])
    lat2, lon2 = math.radians(coord2[0]), math.radians(coord2[1])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c