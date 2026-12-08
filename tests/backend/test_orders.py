"""
Tests for orders API endpoints.
"""
from datetime import datetime

import pytest


ORDERS = "/api/orders"
STATUSES = ["Delivered", "Shipped", "Processing", "Backordered"]
WAREHOUSES = ["San Francisco", "London", "Tokyo"]
QUARTERS = {
    "Q1-2025": ["2025-01", "2025-02", "2025-03"],
    "Q2-2025": ["2025-04", "2025-05", "2025-06"],
    "Q3-2025": ["2025-07", "2025-08", "2025-09"],
    "Q4-2025": ["2025-10", "2025-11", "2025-12"],
}


def ids(orders):
    return {o["id"] for o in orders}


class TestOrdersEndpoints:
    """Test suite for order-related endpoints."""

    def test_get_all_orders(self, client):
        """Test getting all orders returns the full dataset with the model's fields."""
        response = client.get(ORDERS)
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 250

        for field in ["id", "order_number", "customer", "items", "status", "order_date",
                      "expected_delivery", "total_value", "warehouse", "category"]:
            assert field in data[0]

    def test_order_ids_unique(self, client):
        """Test ids and order numbers are unique.

        The Orders table uses the id as its v-for key, and /api/orders/{id} can only return one
        order per id. Ten orders once reused the ids 201-210, which this test now guards against.
        """
        data = client.get(ORDERS).json()
        assert len(ids(data)) == len(data)
        assert len({o["order_number"] for o in data}) == len(data)

    def test_order_values(self, client):
        """Test every order has a positive value, a parseable date and at least one item."""
        for order in client.get(ORDERS).json():
            assert order["total_value"] > 0
            datetime.fromisoformat(order["order_date"])
            assert isinstance(order["items"], list) and len(order["items"]) > 0
            assert order["status"] in STATUSES

    @pytest.mark.parametrize("warehouse", WAREHOUSES)
    def test_filter_by_warehouse(self, client, warehouse):
        """Test the warehouse filter returns only orders from that warehouse."""
        data = client.get(ORDERS, params={"warehouse": warehouse}).json()
        assert len(data) > 0
        assert all(o["warehouse"] == warehouse for o in data)

    def test_filter_by_category(self, client):
        """Test the category filter returns only that category, matching case-insensitively."""
        data = client.get(ORDERS, params={"category": "sensors"}).json()
        assert len(data) > 0
        assert all(o["category"].lower() == "sensors" for o in data)

    @pytest.mark.parametrize("status", STATUSES)
    def test_filter_by_status(self, client, status):
        """Test the status filter returns only orders with that status."""
        data = client.get(ORDERS, params={"status": status.lower()}).json()
        assert len(data) > 0
        assert all(o["status"] == status for o in data)

    def test_status_filter_ignores_case(self, client):
        """Test the filter bar's lowercase values match the data's capitalised statuses."""
        lower = client.get(ORDERS, params={"status": "delivered"}).json()
        upper = client.get(ORDERS, params={"status": "DELIVERED"}).json()
        assert ids(lower) == ids(upper)
        assert len(lower) > 0

    def test_filter_by_month(self, client):
        """Test a month filter returns only orders placed in that month."""
        data = client.get(ORDERS, params={"month": "2025-03"}).json()
        assert len(data) > 0
        assert all(o["order_date"].startswith("2025-03") for o in data)

    @pytest.mark.parametrize("quarter,months", QUARTERS.items())
    def test_filter_by_quarter(self, client, quarter, months):
        """Test a quarter value for month returns only orders from its three months."""
        data = client.get(ORDERS, params={"month": quarter}).json()
        assert len(data) > 0
        assert all(o["order_date"][:7] in months for o in data)

    def test_quarters_cover_every_order(self, client):
        """Test the four quarters together contain every order exactly once."""
        all_ids = ids(client.get(ORDERS).json())
        quarter_ids = [ids(client.get(ORDERS, params={"month": q}).json()) for q in QUARTERS]

        assert set().union(*quarter_ids) == all_ids
        assert sum(len(q) for q in quarter_ids) == len(all_ids)

    def test_combined_filters_intersect(self, client):
        """Test combining filters returns exactly the orders matching every filter."""
        filters = {"warehouse": "Tokyo", "status": "shipped", "month": "Q1-2025"}
        combined = ids(client.get(ORDERS, params=filters).json())

        expected = ids(client.get(ORDERS).json())
        for key, value in filters.items():
            expected &= ids(client.get(ORDERS, params={key: value}).json())

        assert combined == expected

    def test_all_value_means_no_filter(self, client):
        """Test 'all' for every filter returns the same orders as no filters."""
        params = {"warehouse": "all", "category": "all", "status": "all", "month": "all"}
        assert ids(client.get(ORDERS, params=params).json()) == ids(client.get(ORDERS).json())

    def test_no_matching_orders(self, client):
        """Test a filter that matches nothing returns an empty list, not an error."""
        response = client.get(ORDERS, params={"warehouse": "Nowhere"})
        assert response.status_code == 200
        assert response.json() == []

    def test_status_counts_add_up(self, client):
        """Test the per-status results partition the full order list."""
        total = len(client.get(ORDERS).json())
        counts = [len(client.get(ORDERS, params={"status": s}).json()) for s in STATUSES]
        assert sum(counts) == total

    def test_warehouse_counts_add_up(self, client):
        """Test the per-warehouse results partition the full order list."""
        total = len(client.get(ORDERS).json())
        counts = [len(client.get(ORDERS, params={"warehouse": w}).json()) for w in WAREHOUSES]
        assert sum(counts) == total

    def test_get_order_by_id(self, client):
        """Test getting a single order by id."""
        response = client.get(f"{ORDERS}/1")
        assert response.status_code == 200

        order = response.json()
        assert order["id"] == "1"
        assert order["order_number"] == "ORD-2025-0001"

    def test_get_nonexistent_order(self, client):
        """Test getting an order that doesn't exist."""
        response = client.get(f"{ORDERS}/nonexistent-id-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
