"""
Tests for restocking API endpoints and the restocking fields on demand forecasts.
"""
from datetime import datetime, timedelta

import pytest

import mock_data


@pytest.fixture(autouse=True)
def reset_restocking_orders():
    """Empty the in-memory store around each test.

    restocking_orders is module-level state shared by every request, so without
    this, orders created in one test would leak into the next.
    """
    mock_data.restocking_orders.clear()
    yield
    mock_data.restocking_orders.clear()


def get_forecasts(client):
    """Return demand forecasts keyed by SKU."""
    return {f["item_sku"]: f for f in client.get("/api/demand").json()}


class TestDemandRestockingFields:
    """Test the pricing fields that the Restocking tab depends on."""

    def test_demand_forecast_restocking_fields_types(self, client):
        """Test that every forecast has a positive unit cost and lead time."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        data = response.json()
        assert len(data) > 0

        for forecast in data:
            assert isinstance(forecast["unit_cost"], (int, float))
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["unit_cost"] > 0
            assert forecast["lead_time_days"] > 0


class TestRestockingOrderEndpoints:
    """Test suite for restocking order endpoints."""

    def test_get_all_restocking_orders_empty(self, client):
        """Test that the store starts empty."""
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restocking_order(self, client):
        """Test submitting a valid order and reading it back."""
        payload = {"budget": 50000, "items": [{"sku": "WDG-001", "quantity": 100}]}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert order["budget"] == 50000
        assert len(order["items"]) == 1
        assert order["items"][0]["name"] == "Industrial Widget Type A"

        listing = client.get("/api/restocking-orders").json()
        assert len(listing) == 1
        assert listing[0]["id"] == order["id"]

    def test_restocking_order_total_calculation(self, client):
        """Test that the total uses server-side unit costs."""
        forecasts = get_forecasts(client)
        payload = {
            "budget": 100000,
            "items": [
                {"sku": "WDG-001", "quantity": 10},
                {"sku": "GSK-203", "quantity": 20},
            ],
        }
        order = client.post("/api/restocking-orders", json=payload).json()

        expected = 10 * forecasts["WDG-001"]["unit_cost"] + 20 * forecasts["GSK-203"]["unit_cost"]
        assert abs(order["total_cost"] - expected) < 0.01
        for item in order["items"]:
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01

    def test_restocking_order_lead_time_calculation(self, client):
        """Test that lead time is the slowest item and delivery date follows from it."""
        forecasts = get_forecasts(client)
        payload = {
            "budget": 100000,
            "items": [
                {"sku": "FLT-405", "quantity": 10},
                {"sku": "MTR-304", "quantity": 1},
            ],
        }
        order = client.post("/api/restocking-orders", json=payload).json()

        expected_lead = max(forecasts["FLT-405"]["lead_time_days"], forecasts["MTR-304"]["lead_time_days"])
        assert order["lead_time_days"] == expected_lead

        submitted = datetime.fromisoformat(order["submitted_date"])
        delivery = datetime.fromisoformat(order["expected_delivery"])
        assert delivery - submitted == timedelta(days=expected_lead)

    def test_restocking_orders_newest_first(self, client):
        """Test that the listing returns the most recent order first."""
        for _ in range(2):
            client.post("/api/restocking-orders", json={"budget": 1000, "items": [{"sku": "FLT-405", "quantity": 1}]})

        listing = client.get("/api/restocking-orders").json()
        assert len(listing) == 2
        assert listing[0]["submitted_date"] >= listing[1]["submitted_date"]

    def test_create_restocking_order_over_budget(self, client):
        """Test that an order costing more than the budget is rejected."""
        payload = {"budget": 100, "items": [{"sku": "MTR-304", "quantity": 1}]}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400
        assert "exceeds budget" in response.json()["detail"]
        assert client.get("/api/restocking-orders").json() == []

    def test_create_restocking_order_unknown_sku(self, client):
        """Test that a SKU not in the demand forecast is rejected."""
        payload = {"budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}]}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_create_restocking_order_empty(self, client):
        """Test that an order with no items is rejected."""
        response = client.post("/api/restocking-orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_create_restocking_order_zero_quantity(self, client):
        """Test that a zero quantity is rejected."""
        payload = {"budget": 1000, "items": [{"sku": "FLT-405", "quantity": 0}]}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400

    def test_create_restocking_order_duplicate_sku(self, client):
        """Test that listing the same SKU twice is rejected."""
        payload = {
            "budget": 1000,
            "items": [{"sku": "FLT-405", "quantity": 1}, {"sku": "FLT-405", "quantity": 1}],
        }
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400

    def test_create_restocking_order_missing_budget(self, client):
        """Test that Pydantic rejects a request without a budget."""
        response = client.post("/api/restocking-orders", json={"items": [{"sku": "FLT-405", "quantity": 1}]})
        assert response.status_code == 422
