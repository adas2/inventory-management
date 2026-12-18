"""
Tests for reports, dashboard KPI fields, and purchase order API endpoints.
"""
import pytest

import main


class TestReportsEndpoints:
    """Test suite for the quarterly and monthly report endpoints."""

    def test_get_quarterly_reports(self, client):
        """Test getting quarterly reports without filters."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        for quarter in data:
            for field in ["quarter", "total_orders", "total_revenue",
                          "delivered_orders", "avg_order_value", "fulfillment_rate"]:
                assert field in quarter

    def test_quarterly_totals_match_orders(self, client):
        """Test that quarterly order counts add up to all orders."""
        orders = client.get("/api/orders").json()
        quarters = client.get("/api/reports/quarterly").json()
        assert sum(q["total_orders"] for q in quarters) == len(orders)

    def test_get_quarterly_reports_by_warehouse(self, client):
        """Test that the warehouse filter changes quarterly results."""
        orders = client.get("/api/orders?warehouse=Tokyo").json()
        quarters = client.get("/api/reports/quarterly?warehouse=Tokyo").json()

        assert sum(q["total_orders"] for q in quarters) == len(orders)
        expected_revenue = sum(o["total_value"] for o in orders)
        assert abs(sum(q["total_revenue"] for q in quarters) - expected_revenue) < 0.1

    def test_get_quarterly_reports_by_category(self, client):
        """Test that the category filter changes quarterly results."""
        orders = client.get("/api/orders?category=Sensors").json()
        quarters = client.get("/api/reports/quarterly?category=Sensors").json()
        assert sum(q["total_orders"] for q in quarters) == len(orders)

    def test_get_quarterly_reports_by_month(self, client):
        """Test that a month filter returns only that month's quarter."""
        quarters = client.get("/api/reports/quarterly?month=2025-03").json()
        assert [q["quarter"] for q in quarters] == ["Q1-2025"]

    def test_quarterly_fulfillment_rate_calculation(self, client):
        """Test fulfillment rate and average order value calculations."""
        for q in client.get("/api/reports/quarterly").json():
            assert abs(q["fulfillment_rate"] - q["delivered_orders"] / q["total_orders"] * 100) < 0.1
            assert abs(q["avg_order_value"] - q["total_revenue"] / q["total_orders"]) < 0.01

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends sorted by month."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert len(data) > 0
        months = [m["month"] for m in data]
        assert months == sorted(months)
        for month in data:
            for field in ["month", "order_count", "revenue", "delivered_count"]:
                assert field in month

    def test_get_monthly_trends_multiple_filters(self, client):
        """Test monthly trends with warehouse, category and status filters combined."""
        query = "warehouse=London&category=Sensors&status=Delivered"
        orders = client.get(f"/api/orders?{query}").json()
        months = client.get(f"/api/reports/monthly-trends?{query}").json()

        assert sum(m["order_count"] for m in months) == len(orders)
        # With status=Delivered every counted order is delivered
        for month in months:
            assert month["delivered_count"] == month["order_count"]

    def test_reports_filter_all_matches_unfiltered(self, client):
        """Test that 'all' filter values behave like no filter."""
        unfiltered = client.get("/api/reports/monthly-trends").json()
        all_values = client.get(
            "/api/reports/monthly-trends?warehouse=all&category=all&status=all&month=all"
        ).json()
        assert unfiltered == all_values


class TestDashboardKpiFields:
    """Test suite for the KPI fields on the dashboard summary."""

    def test_dashboard_kpi_fields_present(self, client):
        """Test that KPI fields are returned."""
        data = client.get("/api/dashboard/summary").json()
        assert "total_orders" in data
        assert "orders_fulfilled" in data
        assert "fill_rate" in data

    def test_dashboard_kpis_follow_filters(self, client):
        """Test that KPI values are calculated from the filtered orders."""
        orders = client.get("/api/orders?warehouse=Tokyo&category=Sensors").json()
        data = client.get("/api/dashboard/summary?warehouse=Tokyo&category=Sensors").json()

        delivered = sum(1 for o in orders if o["status"] == "Delivered")
        backordered = sum(1 for o in orders if o["status"] == "Backordered")

        assert data["total_orders"] == len(orders)
        assert data["orders_fulfilled"] == delivered
        assert abs(data["fill_rate"] - (len(orders) - backordered) / len(orders) * 100) < 0.1


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    @pytest.fixture(autouse=True)
    def reset_purchase_orders(self):
        """Purchase orders live in memory; clear them around each test."""
        saved = list(main.purchase_orders)
        main.purchase_orders.clear()
        yield
        main.purchase_orders.clear()
        main.purchase_orders.extend(saved)

    @pytest.fixture
    def po_request(self, client):
        """A valid purchase order request for the first backlog item."""
        backlog_item = client.get("/api/backlog").json()[0]
        return {
            "backlog_item_id": backlog_item["id"],
            "supplier_name": "Acme Supply",
            "quantity": 100,
            "unit_cost": 12.5,
            "expected_delivery_date": "2025-12-31",
            "notes": "Rush order"
        }

    def test_create_purchase_order(self, client, po_request):
        """Test creating a purchase order."""
        response = client.post("/api/purchase-orders", json=po_request)
        assert response.status_code == 201

        po = response.json()
        assert po["id"]
        assert po["status"] == "Pending"
        assert po["backlog_item_id"] == po_request["backlog_item_id"]
        assert po["quantity"] == 100

    def test_backlog_flags_item_with_purchase_order(self, client, po_request):
        """Test that the backlog reports has_purchase_order after creation."""
        client.post("/api/purchase-orders", json=po_request)
        backlog = client.get("/api/backlog").json()
        item = next(b for b in backlog if b["id"] == po_request["backlog_item_id"])
        assert item["has_purchase_order"] is True

    def test_get_purchase_order_by_backlog_item(self, client, po_request):
        """Test getting the purchase order for a backlog item."""
        created = client.post("/api/purchase-orders", json=po_request).json()
        response = client.get(f"/api/purchase-orders/{po_request['backlog_item_id']}")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_get_nonexistent_purchase_order(self, client):
        """Test getting a purchase order that doesn't exist."""
        response = client.get("/api/purchase-orders/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client, po_request):
        """Test creating a purchase order for a backlog item that doesn't exist."""
        po_request["backlog_item_id"] = "nonexistent-999"
        response = client.post("/api/purchase-orders", json=po_request)
        assert response.status_code == 404

    def test_create_duplicate_purchase_order(self, client, po_request):
        """Test that a backlog item can only have one purchase order."""
        assert client.post("/api/purchase-orders", json=po_request).status_code == 201
        response = client.post("/api/purchase-orders", json=po_request)
        assert response.status_code == 400
        assert "already" in response.json()["detail"].lower()

    @pytest.mark.parametrize("field,value", [
        ("quantity", 0),
        ("unit_cost", -1),
        ("supplier_name", "   "),
    ])
    def test_create_purchase_order_invalid_input(self, client, po_request, field, value):
        """Test that invalid quantities, costs and supplier names are rejected."""
        po_request[field] = value
        response = client.post("/api/purchase-orders", json=po_request)
        assert response.status_code == 400

    def test_create_purchase_order_missing_field(self, client, po_request):
        """Test that a missing required field fails validation."""
        del po_request["supplier_name"]
        response = client.post("/api/purchase-orders", json=po_request)
        assert response.status_code == 422
