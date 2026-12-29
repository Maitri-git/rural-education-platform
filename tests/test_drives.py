"""Tests for education drive endpoints."""

from fastapi.testclient import TestClient


def test_create_and_retrieve_drives(client: TestClient) -> None:
    """Verify creating, listing, and retrieving an education drive by ID."""
    payload = {
        "title": "Monsoon Literacy Drive",
        "description": "Primary reading and numeracy camp",
        "location": "Wardha District, Maharashtra",
        "start_date": "2027-01-10",
        "end_date": "2027-01-15",
        "capacity": 50,
        "status": "active",
    }

    create_resp = client.post("/api/v1/drives", json=payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["id"] >= 1
    assert created["title"] == payload["title"]
    assert created["location"] == payload["location"]
    assert created["capacity"] == 50
    assert created["status"] == "active"

    list_resp = client.get("/api/v1/drives")
    assert list_resp.status_code == 200
    drives = list_resp.json()
    assert len(drives) == 1
    assert drives[0]["id"] == created["id"]

    detail_resp = client.get(f"/api/v1/drives/{created['id']}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == created["id"]
    assert detail_resp.json()["title"] == payload["title"]


def test_get_missing_drive_returns_404(client: TestClient) -> None:
    """Verify requesting a nonexistent drive ID returns 404."""
    response = client.get("/api/v1/drives/9999")
    assert response.status_code == 404


def test_create_drive_rejects_invalid_inputs(client: TestClient) -> None:
    """Verify invalid dates, capacity, and blank title return 422."""
    invalid_date_payload = {
        "title": "Bad Date Drive",
        "location": "Sitapur",
        "start_date": "2027-02-10",
        "end_date": "2027-02-05",
        "capacity": 20,
    }
    assert client.post("/api/v1/drives", json=invalid_date_payload).status_code == 422

    invalid_capacity_payload = {
        "title": "   ",
        "location": "Sitapur",
        "start_date": "2027-02-10",
        "end_date": "2027-02-12",
        "capacity": 0,
    }
    assert client.post("/api/v1/drives", json=invalid_capacity_payload).status_code == 422
