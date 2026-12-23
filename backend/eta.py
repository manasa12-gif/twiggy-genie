import math

EARTH_KM = 6371.0
MINUTES_PER_KM = 4            # about 15 km/h average city delivery speed
DEFAULT_TRAVEL_MINUTES = 15   # used when the user has no location yet
MIN_TRAVEL_MINUTES = 5


def distance_km(lat1, lng1, lat2, lng2):
    """Straight-line distance between two points on Earth (haversine formula)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_KM * math.asin(math.sqrt(a))


def travel_minutes(user_lat, user_lng, rest_lat, rest_lng):
    if None in (user_lat, user_lng, rest_lat, rest_lng):
        return DEFAULT_TRAVEL_MINUTES
    km = distance_km(user_lat, user_lng, rest_lat, rest_lng)
    return max(MIN_TRAVEL_MINUTES, round(km * MINUTES_PER_KM))


def delivery_eta(prep_minutes, travel):
    """Delivery ETA = preparation time + travel time."""
    return int(prep_minutes) + int(travel)