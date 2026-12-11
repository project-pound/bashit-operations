from __future__ import annotations

import json
from types import SimpleNamespace

import app as operations_app


def test_home_serves_review_buttons_and_wiring():
    response = operations_app.app.test_client().get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "bindReviewActions($(" + chr(39) + "vendorsPane" + chr(39) + ")" in html
    for action in ("request", "reject", "approve"):
        assert f'data-action="{action}"' in html
        assert f'type="button" data-action="{action}"' in html


def test_review_actions_are_forwarded_to_the_backend(monkeypatch):
    monkeypatch.setenv("PARTYPUP_API_URL", "http://backend.test:8001")
    forwarded = []

    def fake_request(method, url, **kwargs):
        forwarded.append((method, url, kwargs))
        return SimpleNamespace(content=b'{"ok":true}', status_code=200,
                               headers={"Content-Type": "application/json"})

    monkeypatch.setattr(operations_app.requests, "request", fake_request)
    client = operations_app.app.test_client()
    for decision in ("request_changes", "reject", "approve"):
        response = client.post(
            "/api/v1/admin/vendors/vendor-1/review",
            data=json.dumps({"decision": decision, "review_note": "test"}),
            content_type="application/json",
            headers={"Authorization": "Bearer test-token"},
        )
        assert response.status_code == 200
        assert response.json == {"ok": True}

    assert [method for method, _, _ in forwarded] == ["POST"] * 3
    assert [url for _, url, _ in forwarded] == [
        "http://backend.test:8001/api/v1/admin/vendors/vendor-1/review"
    ] * 3
    for _, _, kwargs in forwarded:
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"
        assert kwargs["timeout"] == (5, 30)