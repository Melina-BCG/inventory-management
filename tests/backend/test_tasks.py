"""
Tests for tasks API endpoints (profile menu > Tasks dialog).
"""
import pytest

import mock_data


@pytest.fixture(autouse=True)
def clear_tasks():
    """Tasks are in-memory module state; start every test from an empty list."""
    # clear() rather than reassigning: main.py imported this same list object.
    mock_data.tasks.clear()
    yield
    mock_data.tasks.clear()


def create(client, **overrides):
    payload = {"title": "Review Q4 stock levels", "priority": "high", "dueDate": "2025-10-08"}
    payload.update(overrides)
    return client.post("/api/tasks", json=payload)


class TestTasksEndpoints:
    """Test suite for task-related endpoints."""

    def test_get_tasks_empty(self, client):
        """Test that the task list starts empty."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns it as pending with the client's field names."""
        response = create(client)
        assert response.status_code == 201

        task = response.json()
        assert task["title"] == "Review Q4 stock levels"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-10-08"
        assert task["status"] == "pending"
        assert isinstance(task["id"], str)

    def test_create_task_trims_title(self, client):
        """Test that surrounding whitespace is removed from the title."""
        response = create(client, title="  Approve Tokyo orders  ")
        assert response.status_code == 201
        assert response.json()["title"] == "Approve Tokyo orders"

    def test_create_task_default_priority(self, client):
        """Test that priority defaults to medium when omitted."""
        response = client.post("/api/tasks", json={"title": "Call supplier", "dueDate": "2025-10-08"})
        assert response.status_code == 201
        assert response.json()["priority"] == "medium"

    def test_task_ids_are_strings(self, client):
        """Test that ids can never equal the frontend's numeric sample-task ids."""
        task = create(client).json()
        assert not isinstance(task["id"], int)
        assert not task["id"].isdigit()

    def test_get_tasks_newest_first(self, client):
        """Test that the list returns the most recently created task first."""
        first = create(client, title="First").json()
        second = create(client, title="Second").json()

        data = client.get("/api/tasks").json()
        assert [t["id"] for t in data] == [second["id"], first["id"]]

    def test_task_ids_unique_after_delete(self, client):
        """Test that deleting a task does not lead to a reused id."""
        first = create(client, title="First").json()
        second = create(client, title="Second").json()
        client.delete(f"/api/tasks/{first['id']}")
        third = create(client, title="Third").json()

        assert third["id"] not in (first["id"], second["id"])

    def test_toggle_task(self, client):
        """Test that PATCH flips pending to completed and back."""
        task = create(client).json()

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test that DELETE removes the task from the list."""
        task = create(client).json()

        response = client.delete(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json()["id"] == task["id"]
        assert client.get("/api/tasks").json() == []

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/TASK-9999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/TASK-9999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_task_blank_title(self, client):
        """Test that a whitespace-only title is rejected."""
        response = create(client, title="   ")
        assert response.status_code == 422

    def test_create_task_invalid_priority(self, client):
        """Test that an unknown priority is rejected."""
        response = create(client, priority="urgent")
        assert response.status_code == 422

    def test_create_task_invalid_due_date(self, client):
        """Test that a malformed due date is rejected."""
        response = create(client, dueDate="next tuesday")
        assert response.status_code == 422

    def test_create_task_missing_due_date(self, client):
        """Test that the due date is required, as the dialog requires it."""
        response = client.post("/api/tasks", json={"title": "No date"})
        assert response.status_code == 422
