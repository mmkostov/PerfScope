from __future__ import annotations

from types import SimpleNamespace


class DummyQueue:
    def __init__(self) -> None:
        self.jobs: list[dict] = []

    def enqueue(self, *args, **kwargs):  # noqa: ANN001
        self.jobs.append({"args": args, "kwargs": kwargs})
        return SimpleNamespace(id="job-1")


def test_create_and_fetch_check(client, monkeypatch):
    from app import routes

    queue = DummyQueue()

    monkeypatch.setattr(routes, "_enforce_submission_rate_limit", lambda request: None)
    monkeypatch.setattr(routes, "get_queue", lambda settings=None: queue)
    monkeypatch.setattr(routes, "get_queue_depth", lambda settings=None: len(queue.jobs))

    create_resp = client.post("/api/checks", json={"url": "http://127.0.0.1:8080"})
    assert create_resp.status_code == 201
    payload = create_resp.json()
    assert payload["status"] == "pending"
    assert payload["id"]

    list_resp = client.get("/api/checks")
    assert list_resp.status_code == 200
    list_payload = list_resp.json()
    assert list_payload["total"] == 1
    assert list_payload["items"][0]["id"] == payload["id"]

    detail_resp = client.get(f"/api/checks/{payload['id']}")
    assert detail_resp.status_code == 200
    detail_payload = detail_resp.json()
    assert detail_payload["submitted_url"] == "http://127.0.0.1:8080"


def test_get_missing_check_returns_404(client):
    resp = client.get("/api/checks/not-found")
    assert resp.status_code == 404


def test_health_and_ready_endpoints(client, monkeypatch):
    from app import routes

    monkeypatch.setattr(routes, "get_redis_connection", lambda settings=None: SimpleNamespace(ping=lambda: True))

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    ready = client.get("/api/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] in {"ok", "degraded"}
