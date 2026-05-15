from urllib.parse import quote_plus

import requests
from flask import render_template, Blueprint, request, current_app, jsonify
from geolib import geohash

TICKET_MASTER_SEGMENT_ID_DICT = {
    "Music": "KZFzniwnSyZfZ7v7nJ",
    "Sports": "KZFzniwnSyZfZ7v7nE",
    "ArtsTheater": "KZFzniwnSyZfZ7v7na",
    "Film": "KZFzniwnSyZfZ7v7nn",
    "Miscellaneous": "KZFzniwnSyZfZ7v7n1",
    "Default": "",
}
GEO_HASH_PRECISION = (
    6  # This equates to a precision of about 0.61 km (reasonably walkable)
)
views = Blueprint("views", __name__)


def make_request(url, params=None, headers=None, timeout=10):
    try:
        response = requests.get(url, params=params, headers=headers, timeout=timeout)
        response.raise_for_status()  # Raises an HTTPError for bad responses (4xx or 5xx)
        return response.json()  # or response.text if you want the raw response

    except requests.exceptions.HTTPError as http_err:
        pass  # Silent error handling
    except requests.exceptions.ConnectionError as conn_err:
        pass  # Silent error handling
    except requests.exceptions.Timeout as timeout_err:
        pass  # Silent error handling
    except requests.exceptions.RequestException as err:
        pass  # Silent error handling
    except ValueError as json_err:
        pass  # Silent error handling
    return None


@views.route("/", methods=["GET"])
def index() -> str:
    """Render the home page.

    Returns
    -------
    str
        Rendered HTML.
    """
    return render_template("index.html")


@views.route("/search", methods=["GET"])
def search_events():
    events = []
    keyword = request.args.get("keyword")
    location = request.args.get("location")
    segment_name = request.args.get("category")
    distance = request.args.get("distance")
    lat = request.args.get("lat")
    lng = request.args.get("lng")
    
    # If lat/lng are provided (from IPInfo or Google Geocoding), use them directly
    if lat and lng:
        lat, lng = float(lat), float(lng)
    else:
        # Fallback to Google Geocoding if no coordinates provided
        google_request_url = f"https://maps.googleapis.com/maps/api/geocode/json?address={quote_plus(location)}&key={current_app.config['GOOGLE_MAPS_API']}"
        google_results = make_request(google_request_url)
        if google_results is None:
            return jsonify(events)
        location_results = google_results["results"]
        if not location_results:
            return jsonify(events)
        lat, lng = (
            location_results[0]["geometry"]["location"]["lat"],
            location_results[0]["geometry"]["location"]["lng"],
        )
    
    geo_hash = geohash.encode(lat, lng, GEO_HASH_PRECISION)
    ticket_master_url = f"https://app.ticketmaster.com/discovery/v2/events.json?apikey={current_app.config['TICKET_MASTER_API']}&keyword={quote_plus(keyword)}&segmentId={TICKET_MASTER_SEGMENT_ID_DICT[segment_name]}&radius={distance}&unit=miles&geoPoint={geo_hash}"
    ticket_master_results = make_request(ticket_master_url)
    if ticket_master_results is None:
        return jsonify(events)
    events = ticket_master_results.get("_embedded", {}).get("events", [])
    return jsonify(events)


@views.route("/event_details", methods=["GET"])
def get_event_details():
    event_id = request.args.get("event_id")
    ticket_master_url = f"https://app.ticketmaster.com/discovery/v2/events/{event_id}?apikey={current_app.config['TICKET_MASTER_API']}"
    ticket_master_results = make_request(ticket_master_url)
    if ticket_master_results is None:
        return jsonify({})
    return jsonify(ticket_master_results)


@views.route("/ipinfo-token", methods=["GET"])
def get_ipinfo_token():
    """Return only the IPInfo token for client-side API calls."""
    return jsonify({"token": current_app.config['IPINFO_API']})


@views.route("/geocode", methods=["GET"])
def get_geocode():
    """Get geocoding from Google Maps API."""
    address = request.args.get("address")
    if not address:
        return jsonify({})
    
    geocoding_url = f"https://maps.googleapis.com/maps/api/geocode/json?address={quote_plus(address)}&key={current_app.config['GOOGLE_MAPS_API']}"
    geocoding_results = make_request(geocoding_url)
    if geocoding_results is None:
        return jsonify({})
    return jsonify(geocoding_results)


@views.route("/venues", methods=["GET"])
def get_venue_details():
    venue_name = request.args.get("venue_name")
    ticket_master_url = f"https://app.ticketmaster.com/discovery/v2/venues?apikey={current_app.config['TICKET_MASTER_API']}&keyword={quote_plus(venue_name)}"
    ticket_master_results = make_request(ticket_master_url)
    if ticket_master_results is None:
        return jsonify({})
    # Return the first venue from the search results
    venues = ticket_master_results.get("_embedded", {}).get("venues", [])
    if venues:
        return jsonify(venues[0])
    return jsonify({})
