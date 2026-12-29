"""Tests for retry-safe student registration endpoints."""

from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.main import app
from app.models.registration import Registration


def _create_sample_drive(client: TestClient, *, capacity: int = 30) -> int:
    response = client.post(
        "/api/v1/drives",
        json={
            "title": "Village STEM Camp",
            "location": "Barabanki, UP",
            "start_date": "2027-03-01",
            "end_date": "2027-03-05",
            "capacity": capacity,
        },
    )
    assert response.status_code == 201
    return int(response.json()["id"])


def test_successful_student_registration_and_listing(client: TestClient) -> None:
    """Verify registering a student and listing registrations for a drive."""
    drive_id = _create_sample_drive(client)
    payload = {
        "full_name": "Asha Devi",
        "age": 11,
        "guardian_contact": "+91-9876543210",
    }

    reg_resp = client.post(
        f"/api/v1/drives/{drive_id}/registrations",
        json=payload,
        headers={"Idempotency-Key": "reg-key-001"},
    )
    assert reg_resp.status_code == 201
    reg = reg_resp.json()
    assert reg["drive_id"] == drive_id
    assert reg["idempotency_key"] == "reg-key-001"
    assert reg["student"]["full_name"] == "Asha Devi"
    assert reg["student"]["age"] == 11

    list_resp = client.get(f"/api/v1/drives/{drive_id}/registrations")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["id"] == reg["id"]


def test_identical_retry_returns_original_registration(
    client: TestClient,
    db_session: Session,
) -> None:
    """Verify repeating a request with the same Idempotency-Key and payload does not duplicate."""
    drive_id = _create_sample_drive(client)
    payload = {
        "full_name": "Rohan Verma",
        "age": 12,
        "guardian_contact": "9811122233",
    }
    headers = {"Idempotency-Key": "retry-key-123"}

    first = client.post(f"/api/v1/drives/{drive_id}/registrations", json=payload, headers=headers)
    second = client.post(f"/api/v1/drives/{drive_id}/registrations", json=payload, headers=headers)

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["student_id"] == second.json()["student_id"]

    count = db_session.scalar(select(func.count()).select_from(Registration))
    assert count == 1


def test_same_idempotency_key_with_different_payload_returns_409(client: TestClient) -> None:
    """Verify reusing an Idempotency-Key with a different payload returns 409 Conflict."""
    drive_id = _create_sample_drive(client)
    headers = {"Idempotency-Key": "shared-key-001"}

    first = client.post(
        f"/api/v1/drives/{drive_id}/registrations",
        json={"full_name": "Meera Kumari", "age": 9, "guardian_contact": "9000011111"},
        headers=headers,
    )
    assert first.status_code == 201

    conflict = client.post(
        f"/api/v1/drives/{drive_id}/registrations",
        json={"full_name": "Kavita Singh", "age": 10, "guardian_contact": "9000022222"},
        headers=headers,
    )
    assert conflict.status_code == 409


def test_duplicate_student_registration_is_prevented(
    client: TestClient,
    db_session: Session,
) -> None:
    """Verify registering the same student twice for the same drive returns 409 Conflict."""
    drive_id = _create_sample_drive(client)
    payload = {
        "full_name": "Sita Patel",
        "age": 10,
        "guardian_contact": "9988776655",
    }

    first = client.post(
        f"/api/v1/drives/{drive_id}/registrations",
        json=payload,
        headers={"Idempotency-Key": "dup-check-1"},
    )
    assert first.status_code == 201

    duplicate = client.post(
        f"/api/v1/drives/{drive_id}/registrations",
        json=payload,
        headers={"Idempotency-Key": "dup-check-2"},
    )
    assert duplicate.status_code == 409

    count = db_session.scalar(select(func.count()).select_from(Registration))
    assert count == 1


def test_concurrent_duplicate_requests_do_not_create_duplicates(
    client: TestClient,
    session_factory: sessionmaker[Session],
) -> None:
    """Verify concurrent retries and concurrent duplicate student requests stay duplicate-free."""
    drive_id = _create_sample_drive(client)

    # 1. Concurrent identical retries with the same Idempotency-Key
    retry_payload = {
        "full_name": "Vikram Yadav",
        "age": 13,
        "guardian_contact": "9123456789",
    }

    def send_retry(_: int) -> tuple[int, int]:
        with TestClient(app) as thread_client:
            resp = thread_client.post(
                f"/api/v1/drives/{drive_id}/registrations",
                json=retry_payload,
                headers={"Idempotency-Key": "concurrent-retry-key"},
            )
            return resp.status_code, int(resp.json()["id"])

    with ThreadPoolExecutor(max_workers=5) as pool:
        retry_results = list(pool.map(send_retry, range(5)))

    assert all(status_code == 201 for status_code, _ in retry_results)
    assert len({reg_id for _, reg_id in retry_results}) == 1

    # 2. Concurrent requests for the same student with distinct Idempotency-Keys
    dup_payload = {
        "full_name": "Neha Sharma",
        "age": 11,
        "guardian_contact": "9111222333",
    }

    def send_distinct_key(idx: int) -> int:
        with TestClient(app) as thread_client:
            resp = thread_client.post(
                f"/api/v1/drives/{drive_id}/registrations",
                json=dup_payload,
                headers={"Idempotency-Key": f"concurrent-dup-key-{idx}"},
            )
            return resp.status_code

    with ThreadPoolExecutor(max_workers=5) as pool:
        dup_statuses = list(pool.map(send_distinct_key, range(5)))

    assert dup_statuses.count(201) == 1
    assert dup_statuses.count(409) == 4

    with session_factory() as verify_db:
        total = verify_db.scalar(select(func.count()).select_from(Registration))
        assert total == 2


def test_registration_invalid_inputs_and_missing_drive(client: TestClient) -> None:
    """Verify missing drives return 404 and invalid inputs return 422."""
    missing_drive = client.post(
        "/api/v1/drives/9999/registrations",
        json={"full_name": "Anil Das", "age": 10},
        headers={"Idempotency-Key": "missing-drive-key"},
    )
    assert missing_drive.status_code == 404

    missing_list = client.get("/api/v1/drives/9999/registrations")
    assert missing_list.status_code == 404

    drive_id = _create_sample_drive(client)

    missing_header = client.post(
        f"/api/v1/drives/{drive_id}/registrations",
        json={"full_name": "Anil Das", "age": 10},
    )
    assert missing_header.status_code == 422

    blank_header = client.post(
        f"/api/v1/drives/{drive_id}/registrations",
        json={"full_name": "Anil Das", "age": 10},
        headers={"Idempotency-Key": "   "},
    )
    assert blank_header.status_code == 422

    invalid_age = client.post(
        f"/api/v1/drives/{drive_id}/registrations",
        json={"full_name": "Anil Das", "age": 0},
        headers={"Idempotency-Key": "bad-age-key"},
    )
    assert invalid_age.status_code == 422
