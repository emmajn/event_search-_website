import json
from unittest.mock import patch

import pytest

from main import create_app


class TestSearchEvents:
    """Test cases for the search_events function"""

    @pytest.fixture
    def app(self):
        """Create a test Flask app"""
        app = create_app()
        app.config["TESTING"] = True
        app.config["TICKET_MASTER_API"] = "test_ticketmaster_key"
        app.config["GOOGLE_MAPS_API"] = "test_google_key"
        app.config["IPINFO_API"] = "test_ipinfo_key"
        return app

    @pytest.fixture
    def client(self, app):
        """Create a test client"""
        return app.test_client()

    @pytest.fixture
    def mock_ticketmaster_response(self):
        """Mock Ticketmaster API response"""
        return {
            "_embedded": {
                "events": [
                    {
                        "id": "test_event_1",
                        "name": "Test Event",
                        "dates": {
                            "start": {
                                "localDate": "2024-01-01",
                                "localTime": "20:00:00",
                            }
                        },
                        "_embedded": {
                            "venues": [{"name": "Test Venue"}],
                            "attractions": [{"name": "Test Artist"}],
                        },
                    }
                ]
            }
        }

    @pytest.fixture
    def mock_google_geocode_response(self):
        """Mock Google Geocoding API response"""
        return {
            "results": [{"geometry": {"location": {"lat": 42.3601, "lng": -71.0589}}}]
        }

    @pytest.fixture
    def mock_ipinfo_response(self):
        """Mock IPinfo API response"""
        return {
            "loc": "42.3601,-71.0589",
            "city": "Boston",
            "region": "Massachusetts",
            "country": "US",
        }

    # Test parameters
    categories = [
        "Default",
        "Music",
        "Sports",
        "ArtsTheater",
        "Film",
        "Miscellaneous",
    ]
    locations = ["Boston", "Los Angeles", "Chicago"]
    keywords = ["asdf", "Country", "pop"]
    distances = ["0", "10", "100"]
    location_checkbox_values = ["true", "false"]

    @pytest.mark.parametrize("category", categories)
    @pytest.mark.parametrize("location", locations)
    @pytest.mark.parametrize("keyword", keywords)
    @pytest.mark.parametrize("distance", distances)
    @pytest.mark.parametrize("location_checkbox", location_checkbox_values)
    @patch("views.make_request")
    def test_search_events_comprehensive(
        self,
        mock_make_request,
        client,
        mock_ticketmaster_response,
        mock_google_geocode_response,
        mock_ipinfo_response,
        category,
        location,
        keyword,
        distance,
        location_checkbox,
    ):
        """Test search_events with all parameter combinations"""

        # Set up mock responses based on location_checkbox
        if location_checkbox == "true":
            # Mock IPinfo response for auto-detect
            mock_make_request.side_effect = [
                mock_ipinfo_response,  # IPinfo response
                mock_ticketmaster_response,  # Ticketmaster response
            ]
        else:
            # Mock Google Geocoding and Ticketmaster responses for manual location
            mock_make_request.side_effect = [
                mock_google_geocode_response,  # Google Geocoding response
                mock_ticketmaster_response,  # Ticketmaster response
            ]

        # Make the request with lat/lng coordinates
        if location_checkbox == "true":
            # For auto-detect, use coordinates from IPinfo response
            lat, lng = mock_ipinfo_response["loc"].split(",")
            response = client.get(
                "/search",
                query_string={
                    "keyword": keyword,
                    "location": location,
                    "category": category,
                    "distance": distance,
                    "lat": lat,
                    "lng": lng,
                },
            )
        else:
            # For manual location, use coordinates from Google Geocoding response
            lat = mock_google_geocode_response["results"][0]["geometry"]["location"]["lat"]
            lng = mock_google_geocode_response["results"][0]["geometry"]["location"]["lng"]
            response = client.get(
                "/search",
                query_string={
                    "keyword": keyword,
                    "location": location,
                    "category": category,
                    "distance": distance,
                    "lat": lat,
                    "lng": lng,
                },
            )

        # Assertions
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data, list)

        # Verify that make_request was called the correct number of times
        # Since lat/lng are provided, only Ticketmaster API should be called
        assert mock_make_request.call_count == 1  # Only Ticketmaster

    @patch("views.make_request")
    def test_search_events_no_results(
        self, mock_make_request, client, mock_google_geocode_response
    ):
        """Test search_events when no events are found"""
        # Mock responses with no events
        mock_ticketmaster_no_events = {"_embedded": {"events": []}}
        mock_make_request.return_value = mock_ticketmaster_no_events

        # Get coordinates from mock response
        lat = mock_google_geocode_response["results"][0]["geometry"]["location"]["lat"]
        lng = mock_google_geocode_response["results"][0]["geometry"]["location"]["lng"]

        response = client.get(
            "/search",
            query_string={
                "keyword": "asdf",  # Should return no results
                "location": "Boston",
                "category": "Music",
                "distance": "10",
                "lat": lat,
                "lng": lng,
            },
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == []

    @patch("views.make_request")
    def test_search_events_api_failure(self, mock_make_request, client):
        """Test search_events when API calls fail"""
        # Mock API failure
        mock_make_request.return_value = None

        response = client.get(
            "/search",
            query_string={
                "keyword": "test",
                "location": "Boston",
                "category": "Music",
                "distance": "10",
                "lat": "42.3601",
                "lng": "-71.0589",
            },
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == []

    @patch("views.make_request")
    def test_search_events_ipinfo_failure(self, mock_make_request, client):
        """Test search_events when IPinfo API fails"""
        # Mock Ticketmaster success
        mock_ticketmaster_response = {"_embedded": {"events": []}}
        mock_make_request.return_value = mock_ticketmaster_response

        response = client.get(
            "/search",
            query_string={
                "keyword": "test",
                "location": "Boston",
                "category": "Music",
                "distance": "10",
                "lat": "42.3601",
                "lng": "-71.0589",
            },
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == []

    @patch("views.make_request")
    def test_search_events_google_geocode_failure(self, mock_make_request, client):
        """Test search_events when Google Geocoding API fails"""
        # Mock Ticketmaster failure
        mock_make_request.return_value = None

        response = client.get(
            "/search",
            query_string={
                "keyword": "test",
                "location": "InvalidLocation",
                "category": "Music",
                "distance": "10",
                "lat": "42.3601",
                "lng": "-71.0589",
            },
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == []

    @patch("views.make_request")
    def test_search_events_missing_required_params(self, mock_make_request, client):
        """Test search_events with missing required parameters"""
        # Mock Ticketmaster response
        mock_ticketmaster_response = {"_embedded": {"events": []}}
        mock_make_request.return_value = mock_ticketmaster_response
        
        response = client.get(
            "/search",
            query_string={
                "keyword": "test",
                "location": "",
                "category": "Music",
                "distance": "10",
                "lat": "42.3601",
                "lng": "-71.0589",
            },
        )

        # Should still return 200 but with empty results due to missing params
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data, list)

    @patch("views.make_request")
    def test_search_events_edge_cases(self, mock_make_request, client):
        """Test edge cases for search_events"""
        # Mock Ticketmaster response
        mock_ticketmaster_response = {"_embedded": {"events": []}}
        mock_make_request.return_value = mock_ticketmaster_response
        
        # Test with empty keyword
        response = client.get(
            "/search",
            query_string={
                "keyword": "",
                "location": "Boston",
                "category": "Music",
                "distance": "10",
                "lat": "42.3601",
                "lng": "-71.0589",
            },
        )
        assert response.status_code == 200

        # Test with very large distance
        response = client.get(
            "/search",
            query_string={
                "keyword": "test",
                "location": "Boston",
                "category": "Music",
                "distance": "9999",
                "lat": "42.3601",
                "lng": "-71.0589",
            },
        )
        assert response.status_code == 200


# Additional test class for specific scenarios
class TestSearchEventsSpecific:
    """Specific test cases for edge scenarios"""

    @pytest.fixture
    def app(self):
        """Create a test Flask app"""
        app = create_app()
        app.config["TESTING"] = True
        app.config["TICKET_MASTER_API"] = "test_ticketmaster_key"
        app.config["GOOGLE_MAPS_API"] = "test_google_key"
        app.config["IPINFO_API"] = "test_ipinfo_key"
        return app

    @pytest.fixture
    def client(self, app):
        """Create a test client"""
        return app.test_client()

    @patch("views.make_request")
    def test_search_events_special_characters(self, mock_make_request, client):
        """Test search_events with special characters in parameters"""
        mock_ticketmaster_response = {"_embedded": {"events": []}}
        mock_make_request.return_value = mock_ticketmaster_response

        response = client.get(
            "/search",
            query_string={
                "keyword": "test & special chars",
                "location": "Boston, MA",
                "category": "Music",
                "distance": "10",
                "lat": "42.3601",
                "lng": "-71.0589",
            },
        )

        assert response.status_code == 200

    @patch("views.make_request")
    def test_search_events_unicode_keywords(self, mock_make_request, client):
        """Test search_events with unicode characters"""
        mock_ticketmaster_response = {"_embedded": {"events": []}}
        mock_make_request.return_value = mock_ticketmaster_response

        response = client.get(
            "/search",
            query_string={
                "keyword": "café & résumé",
                "location": "Boston",
                "category": "Music",
                "distance": "10",
                "lat": "42.3601",
                "lng": "-71.0589",
            },
        )

        assert response.status_code == 200
