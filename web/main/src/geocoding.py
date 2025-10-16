import random
import math
import logging
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut


logger = logging.getLogger(__name__)


def addr_2_location(address, attempt=1, max_attempts=5):
    """
    Convert an address (string) in GeoCode.
    """

    assert isinstance(address, str), f'Address has to be of type String. {type(address)} was provided.'

    try:
        geolocator = Nominatim(user_agent='Food-Nomad')
        location = geolocator.geocode(address)

        return location

    except GeocoderTimedOut as err:
        print(f"GeoCoder timed out: {err}")
        if attempt <= max_attempts:
            return addr_2_location(address, attempt=attempt + 1)
        raise


def randomize_latlng(lat, lng, radius_meters):
    """
    Returns a (lat, lng) tuple randomized within radius_meters of the input point.
    """
    radius_in_degrees = radius_meters / 113100

    angle = random.uniform(0, 2 * math.pi)
    distance = random.uniform(0, radius_in_degrees)

    delta_lat = distance * math.cos(angle)
    delta_lng = distance * math.sin(angle) / math.cos(math.radians(lat))

    logger.debug(f"Original Coordinate: {lng}/{lat}; Randomized Coordinates: {lng + delta_lng} / {lat + delta_lat, lng}")

    return (lat + delta_lat, lng + delta_lng)
