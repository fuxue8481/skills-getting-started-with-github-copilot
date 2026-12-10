"""Backend tests for the Mergington High School activities API.

Tests follow the AAA (Arrange-Act-Assert) pattern.
"""

import copy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    """Provide a TestClient with isolated activity state per test."""
    # Arrange: snapshot the in-memory database so tests don't leak state
    original = copy.deepcopy(activities)
    yield TestClient(app)
    # Teardown: restore the original database
    activities.clear()
    activities.update(original)


def test_get_activities_returns_all_activities(client):
    # Arrange
    expected_count = 9

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert len(data) == expected_count
    assert "Chess Club" in data
    assert data["Chess Club"]["max_participants"] == 12


def test_signup_adds_student_to_activity(client):
    # Arrange
    email = "newstudent@mergington.edu"

    # Act
    response = client.post(
        "/activities/Chess Club/signup", params={"email": email}
    )

    # Assert
    assert response.status_code == 200
    assert response.json()["message"] == f"Signed up {email} for Chess Club"
    assert email in activities["Chess Club"]["participants"]


def test_signup_rejects_duplicate_registration(client):
    # Arrange
    email = "michael@mergington.edu"  # already a Chess Club participant

    # Act
    response = client.post(
        "/activities/Chess Club/signup", params={"email": email}
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up"
    assert activities["Chess Club"]["participants"].count(email) == 1


def test_signup_unknown_activity_returns_404(client):
    # Arrange
    email = "newstudent@mergington.edu"

    # Act
    response = client.post(
        "/activities/Underwater Basket Weaving/signup", params={"email": email}
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_student_from_activity(client):
    # Arrange
    email = "michael@mergington.edu"  # existing Chess Club participant

    # Act
    response = client.delete(
        "/activities/Chess Club/unregister", params={"email": email}
    )

    # Assert
    assert response.status_code == 200
    assert response.json()["message"] == f"Unregistered {email} from Chess Club"
    assert email not in activities["Chess Club"]["participants"]


def test_unregister_not_signed_up_student_returns_400(client):
    # Arrange
    email = "ghost@mergington.edu"  # not signed up anywhere

    # Act
    response = client.delete(
        "/activities/Chess Club/unregister", params={"email": email}
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_unregister_unknown_activity_returns_404(client):
    # Arrange
    email = "michael@mergington.edu"

    # Act
    response = client.delete(
        "/activities/Underwater Basket Weaving/unregister",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_then_unregister_round_trip(client):
    # Arrange
    email = "roundtrip@mergington.edu"

    # Act: sign up, then unregister
    signup_response = client.post(
        "/activities/Science Club/signup", params={"email": email}
    )
    unregister_response = client.delete(
        "/activities/Science Club/unregister", params={"email": email}
    )

    # Assert
    assert signup_response.status_code == 200
    assert unregister_response.status_code == 200
    assert email not in activities["Science Club"]["participants"]
