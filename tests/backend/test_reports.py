"""
Tests for reports API endpoints (quarterly performance and monthly trends).
"""
import pytest


QUARTERLY = "/api/reports/quarterly"
MONTHLY = "/api/reports/monthly-trends"


class TestReportsEndpoints:
    """Test suite for report endpoints and their support for the global filters."""

    def test_get_quarterly_reports(self, client):
        """Test the quarterly report returns one row per quarter with the expected fields."""
        response = client.get(QUARTERLY)
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        for field in ["quarter", "total_orders", "total_revenue", "delivered_orders",
                      "avg_order_value", "fulfillment_rate"]:
            assert field in data[0]

    def test_quarterly_sorted_by_quarter(self, client):
        """Test quarters come back in chronological order."""
        quarters = [q["quarter"] for q in client.get(QUARTERLY).json()]
        assert quarters == sorted(quarters)

    def test_quarterly_totals_match_orders(self, client):
        """Test quarterly totals add up to the full orders list."""
        quarters = client.get(QUARTERLY).json()
        orders = client.get("/api/orders").json()

        assert sum(q["total_orders"] for q in quarters) == len(orders)
        assert sum(q["total_revenue"] for q in quarters) == pytest.approx(
            sum(o["total_value"] for o in orders), abs=0.05)

    def test_quarterly_calculations(self, client):
        """Test average order value and fulfillment rate are derived correctly."""
        for q in client.get(QUARTERLY).json():
            assert q["avg_order_value"] == pytest.approx(q["total_revenue"] / q["total_orders"], abs=0.01)
            assert q["fulfillment_rate"] == pytest.approx(
                q["delivered_orders"] / q["total_orders"] * 100, abs=0.05)
            assert 0 <= q["fulfillment_rate"] <= 100

    def test_get_monthly_trends(self, client):
        """Test the monthly trend returns months in order with the expected fields."""
        response = client.get(MONTHLY)
        assert response.status_code == 200

        data = response.json()
        assert len(data) > 0
        for field in ["month", "order_count", "revenue", "delivered_count"]:
            assert field in data[0]
        months = [m["month"] for m in data]
        assert months == sorted(months)

    def test_revenue_rounded_to_cents(self, client):
        """Test amounts carry no float noise (e.g. 7551977.410000001)."""
        for q in client.get(QUARTERLY).json():
            assert q["total_revenue"] == round(q["total_revenue"], 2)
        for m in client.get(MONTHLY).json():
            assert m["revenue"] == round(m["revenue"], 2)

    def test_month_filter(self, client):
        """Test a month filter narrows both reports to that month and its quarter."""
        monthly = client.get(f"{MONTHLY}?month=2025-01").json()
        assert [m["month"] for m in monthly] == ["2025-01"]

        quarterly = client.get(f"{QUARTERLY}?month=2025-01").json()
        assert [q["quarter"] for q in quarterly] == ["Q1-2025"]
        assert quarterly[0]["total_orders"] == monthly[0]["order_count"]

    def test_quarter_filter(self, client):
        """Test a quarter value for month returns only that quarter's three months."""
        monthly = client.get(f"{MONTHLY}?month=Q2-2025").json()
        assert [m["month"] for m in monthly] == ["2025-04", "2025-05", "2025-06"]

    @pytest.mark.parametrize("query", [
        "warehouse=San Francisco",
        "category=sensors",
        "status=delivered",
        "warehouse=Tokyo&status=shipped&month=2025-03",
    ])
    def test_filters_match_orders_endpoint(self, client, query):
        """Test each filter selects the same orders as /api/orders with that filter."""
        orders = client.get(f"/api/orders?{query}").json()
        quarterly = client.get(f"{QUARTERLY}?{query}").json()
        monthly = client.get(f"{MONTHLY}?{query}").json()

        assert sum(q["total_orders"] for q in quarterly) == len(orders)
        assert sum(m["order_count"] for m in monthly) == len(orders)

    def test_status_filter_fulfillment(self, client):
        """Test filtering to delivered orders gives a 100% fulfillment rate."""
        for q in client.get(f"{QUARTERLY}?status=delivered").json():
            assert q["fulfillment_rate"] == 100.0

    def test_all_value_means_no_filter(self, client):
        """Test 'all' is treated the same as leaving the filter out."""
        unfiltered = client.get(QUARTERLY).json()
        explicit_all = client.get(f"{QUARTERLY}?warehouse=all&category=all&status=all&month=all").json()
        assert explicit_all == unfiltered

    def test_no_matching_orders_returns_empty(self, client):
        """Test a filter with no matching orders returns an empty list, not an error."""
        for endpoint in (QUARTERLY, MONTHLY):
            response = client.get(f"{endpoint}?warehouse=Nowhere")
            assert response.status_code == 200
            assert response.json() == []
