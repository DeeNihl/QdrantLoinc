"""
Tests for FastAPI REST API.
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock


@pytest.fixture
def api_client(mock_ollama_client, mock_qdrant_client):
    """Create test client for API."""
    with patch('api.ollama_client', mock_ollama_client), \
         patch('api.qdrant_client', mock_qdrant_client):

        from api import app
        client = TestClient(app)
        yield client


class TestGeneralEndpoints:
    """Test general API endpoints."""

    def test_root_endpoint(self, api_client):
        """Test root endpoint returns API information."""
        response = api_client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "endpoints" in data

    def test_health_check_healthy(self, api_client, mock_qdrant_client, mock_ollama_client):
        """Test health check with healthy services."""
        response = api_client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "services" in data

    def test_health_check_unhealthy(self, api_client, mock_qdrant_client):
        """Test health check with unhealthy services."""
        mock_qdrant_client.get_collections.side_effect = Exception("Connection failed")

        response = api_client.get("/health")
        assert response.status_code == 503


class TestSearchEndpoints:
    """Test search functionality."""

    def test_search_loinc_success(self, api_client):
        """Test successful LOINC search."""
        search_request = {
            "query": "glucose blood test",
            "limit": 10,
            "min_score": 0.7
        }

        response = api_client.post("/api/search", json=search_request)

        assert response.status_code == 200
        data = response.json()
        assert "query" in data
        assert "results" in data
        assert "count" in data
        assert data["query"] == "glucose blood test"
        assert len(data["results"]) > 0

    def test_search_loinc_validation_error(self, api_client):
        """Test search with invalid parameters."""
        search_request = {
            "query": "",  # Empty query
            "limit": 10
        }

        response = api_client.post("/api/search", json=search_request)
        assert response.status_code == 422  # Validation error

    def test_search_loinc_custom_limit(self, api_client):
        """Test search with custom limit."""
        search_request = {
            "query": "glucose",
            "limit": 5,
            "min_score": 0.8
        }

        response = api_client.post("/api/search", json=search_request)

        assert response.status_code == 200
        data = response.json()
        assert data["count"] <= 5

    def test_search_loinc_embedding_failure(self, api_client, mock_ollama_client):
        """Test search when embedding generation fails."""
        mock_ollama_client.embed.side_effect = Exception("Embedding failed")

        search_request = {
            "query": "glucose",
            "limit": 10
        }

        response = api_client.post("/api/search", json=search_request)
        assert response.status_code == 500


class TestCodeEndpoints:
    """Test LOINC code retrieval endpoints."""

    def test_get_loinc_code_success(self, api_client):
        """Test retrieving a specific LOINC code."""
        response = api_client.get("/api/codes/10001-1")

        assert response.status_code == 200
        data = response.json()
        assert "loinc_code" in data
        assert data["loinc_code"] == "10001-1"
        assert "fully_specified_name" in data

    def test_get_loinc_code_not_found(self, api_client, mock_qdrant_client):
        """Test retrieving non-existent LOINC code."""
        mock_qdrant_client.scroll.return_value = ([], None)

        response = api_client.get("/api/codes/INVALID-CODE")
        assert response.status_code == 404

    def test_list_codes_default_pagination(self, api_client):
        """Test listing codes with default pagination."""
        response = api_client.get("/api/codes")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_list_codes_custom_pagination(self, api_client):
        """Test listing codes with custom pagination."""
        response = api_client.get("/api/codes?limit=5&offset=10")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_list_codes_validation_error(self, api_client):
        """Test listing codes with invalid parameters."""
        response = api_client.get("/api/codes?limit=0")  # Invalid limit
        assert response.status_code == 422


class TestListEndpoints:
    """Test LOINC list management endpoints."""

    def test_create_list_success(self, api_client):
        """Test creating a new LOINC list."""
        list_request = {
            "name": "My Test List",
            "description": "Test list description"
        }

        response = api_client.post("/api/lists", json=list_request)

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "My Test List"
        assert data["description"] == "Test list description"
        assert data["codes"] == []

    def test_create_list_duplicate(self, api_client):
        """Test creating duplicate list."""
        list_request = {
            "name": "Duplicate List",
            "description": "First list"
        }

        # Create first list
        response1 = api_client.post("/api/lists", json=list_request)
        assert response1.status_code == 200

        # Try to create duplicate
        response2 = api_client.post("/api/lists", json=list_request)
        assert response2.status_code == 400

    def test_get_all_lists(self, api_client):
        """Test retrieving all lists."""
        # Create a list first
        list_request = {"name": "Test List 1"}
        api_client.post("/api/lists", json=list_request)

        response = api_client.get("/api/lists")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_get_specific_list(self, api_client):
        """Test retrieving a specific list."""
        # Create a list first
        list_request = {"name": "Specific List"}
        api_client.post("/api/lists", json=list_request)

        response = api_client.get("/api/lists/Specific List")

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Specific List"

    def test_get_list_not_found(self, api_client):
        """Test retrieving non-existent list."""
        response = api_client.get("/api/lists/NonExistent")
        assert response.status_code == 404

    def test_add_codes_to_list_success(self, api_client):
        """Test adding codes to a list."""
        # Create a list
        list_request = {"name": "Code List"}
        api_client.post("/api/lists", json=list_request)

        # Add codes
        add_request = {"codes": ["10001-1"]}
        response = api_client.post("/api/lists/Code List/codes", json=add_request)

        assert response.status_code == 200
        data = response.json()
        assert "10001-1" in data["codes"]

    def test_add_codes_to_list_not_found(self, api_client):
        """Test adding codes to non-existent list."""
        add_request = {"codes": ["10001-1"]}
        response = api_client.post("/api/lists/NonExistent/codes", json=add_request)
        assert response.status_code == 404

    def test_add_invalid_code_to_list(self, api_client, mock_qdrant_client):
        """Test adding non-existent LOINC code to list."""
        # Create a list
        list_request = {"name": "Test List"}
        api_client.post("/api/lists", json=list_request)

        # Mock empty result for invalid code
        mock_qdrant_client.scroll.return_value = ([], None)

        add_request = {"codes": ["INVALID-CODE"]}
        response = api_client.post("/api/lists/Test List/codes", json=add_request)
        assert response.status_code == 404

    def test_add_codes_no_duplicates(self, api_client):
        """Test that duplicate codes are not added to list."""
        # Create a list
        list_request = {"name": "No Dupe List"}
        api_client.post("/api/lists", json=list_request)

        # Add codes twice
        add_request = {"codes": ["10001-1"]}
        api_client.post("/api/lists/No Dupe List/codes", json=add_request)
        response = api_client.post("/api/lists/No Dupe List/codes", json=add_request)

        assert response.status_code == 200
        data = response.json()
        assert data["codes"].count("10001-1") == 1  # Should only appear once

    def test_delete_list_success(self, api_client):
        """Test deleting a list."""
        # Create a list
        list_request = {"name": "Delete Me"}
        api_client.post("/api/lists", json=list_request)

        # Delete it
        response = api_client.delete("/api/lists/Delete Me")

        assert response.status_code == 200
        data = response.json()
        assert "deleted successfully" in data["message"]

    def test_delete_list_not_found(self, api_client):
        """Test deleting non-existent list."""
        response = api_client.delete("/api/lists/NonExistent")
        assert response.status_code == 404


class TestAPIModels:
    """Test Pydantic models."""

    def test_search_request_validation(self):
        """Test SearchRequest validation."""
        from api import SearchRequest

        # Valid request
        request = SearchRequest(query="glucose", limit=10, min_score=0.7)
        assert request.query == "glucose"
        assert request.limit == 10

        # Invalid limit
        with pytest.raises(ValueError):
            SearchRequest(query="test", limit=0)

        # Invalid min_score
        with pytest.raises(ValueError):
            SearchRequest(query="test", min_score=1.5)

    def test_loinc_code_model(self):
        """Test LoincCode model."""
        from api import LoincCode

        code = LoincCode(
            loinc_code="10001-1",
            fully_specified_name="Test Name",
            component="Glucose",
            property="MCnc",
            time="Pt",
            system="Bld",
            scale="Qn",
            method="Test"
        )

        assert code.loinc_code == "10001-1"
        assert code.fully_specified_name == "Test Name"

    def test_add_to_list_request_validation(self):
        """Test AddToListRequest validation."""
        from api import AddToListRequest

        # Valid request
        request = AddToListRequest(codes=["10001-1", "2339-0"])
        assert len(request.codes) == 2

        # Invalid - empty list
        with pytest.raises(ValueError):
            AddToListRequest(codes=[])
