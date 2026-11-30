import uuid

import pytest

from deezy.copilot.evidence import quote_in_text


@pytest.fixture(autouse=True)
def _sign_out(client):
    client.post("/api/copilot/auth/logout")
    yield
    client.post("/api/copilot/auth/logout")


def _register(client, email=None, password="secret123"):
    email = email or f"user-{uuid.uuid4().hex[:10]}@example.com"
    response = client.post(
        "/api/copilot/auth/register",
        json={"email": email, "password": password, "name": "Test"},
    )
    assert response.status_code == 200, response.text
    return email, response


def test_register_seeds_resume_facts(client):
    _register(client)
    facts = client.get("/api/copilot/profile/facts").json()
    assert len(facts) >= 10
    contents = "\n".join(f["content"] for f in facts)
    assert "MVSR Engineering College" in contents
    assert "7.89" in contents
    assert "Palo Alto Networks" in contents
    assert "Blackbucks" not in contents
    # Seed is idempotent.
    again = client.post("/api/copilot/profile/seed").json()
    assert again["inserted"] == 0


def test_profile_fact_crud_and_authz(client):
    _register(client)
    created = client.post(
        "/api/copilot/profile/facts",
        json={"category": "skill", "title": "Note", "content": "Comfortable writing pytest tests.", "source": "user"},
    )
    assert created.status_code == 201, created.text
    fact_id = created.json()["id"]
    updated = client.patch(
        f"/api/copilot/profile/facts/{fact_id}",
        json={"content": "Comfortable writing pytest tests and GitHub Actions workflows."},
    )
    assert updated.status_code == 200
    assert "GitHub Actions" in updated.json()["content"]

    other = f"other-{uuid.uuid4().hex[:10]}@example.com"
    client.post("/api/copilot/auth/logout")
    _register(client, email=other)
    assert client.get("/api/copilot/profile/facts").status_code == 200
    assert client.patch(f"/api/copilot/profile/facts/{fact_id}", json={"title": "Stolen"}).status_code == 404
    assert client.delete(f"/api/copilot/profile/facts/{fact_id}").status_code == 404


def test_application_crud_and_status_validation(client):
    _register(client)
    created = client.post(
        "/api/copilot/applications",
        json={
            "company": "Example Labs",
            "role": "Software Engineering Intern",
            "status": "saved",
            "deadline": "2026-12-15",
            "location": "Hyderabad",
            "url": "https://example.com/jobs/intern",
            "jd": "We need Python and FastAPI.",
        },
    )
    assert created.status_code == 201, created.text
    app_id = created.json()["id"]
    listed = client.get("/api/copilot/applications").json()
    assert any(item["id"] == app_id for item in listed)

    moved = client.patch(f"/api/copilot/applications/{app_id}", json={"status": "applied"})
    assert moved.json()["status"] == "applied"
    assert client.patch(f"/api/copilot/applications/{app_id}", json={"status": "interviewing"}).status_code == 422

    fetched = client.get(f"/api/copilot/applications/{app_id}")
    assert fetched.json()["company"] == "Example Labs"

    assert client.delete(f"/api/copilot/applications/{app_id}").status_code == 200
    assert client.get(f"/api/copilot/applications/{app_id}").status_code == 404


def test_users_cannot_see_each_others_applications(client):
    email_a = f"a-{uuid.uuid4().hex[:10]}@example.com"
    email_b = f"b-{uuid.uuid4().hex[:10]}@example.com"
    _register(client, email=email_a)
    created = client.post(
        "/api/copilot/applications",
        json={"company": "Secret Co", "role": "Intern", "jd": "Python intern in Hyderabad."},
    )
    app_id = created.json()["id"]
    client.post("/api/copilot/auth/logout")
    _register(client, email=email_b)
    assert client.get("/api/copilot/applications").json() == []
    assert client.get(f"/api/copilot/applications/{app_id}").status_code == 404
    assert client.patch(f"/api/copilot/applications/{app_id}", json={"status": "applied"}).status_code == 404
    assert client.delete(f"/api/copilot/applications/{app_id}").status_code == 404
    assert client.post(f"/api/copilot/applications/{app_id}/analyze", json={}).status_code == 404


def test_analyze_scores_fit_with_verbatim_quotes_and_fallback_mode(client):
    _register(client)
    created = client.post(
        "/api/copilot/applications",
        json={
            "company": "Acme",
            "role": "Generative AI Intern",
            "location": "Hyderabad",
            "jd": """
            We are hiring a Software Engineering Intern in Hyderabad.

            Requirements:
            - Python
            - FastAPI
            - React.js
            - Experience building LLM and RAG applications
            - Preferred: Kubernetes
            """,
        },
    )
    app_id = created.json()["id"]
    result = client.post(f"/api/copilot/applications/{app_id}/analyze", json={})
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["analysis_mode"] == "fallback"
    assert body["warning"]
    assert body["score"] == body["application"]["fit_score"]
    assert body["label"] in {"strong", "fair", "weak"}

    facts = "\n".join(item["content"] for item in client.get("/api/copilot/profile/facts").json())
    assessments = body["application"]["assessments"]
    assert assessments
    for item in assessments:
        if item["evidence_quote"]:
            assert quote_in_text(item["evidence_quote"], facts)
        if item["status"] == "met":
            assert item["evidence_quote"]
    texts = " ".join(item["requirement"]["text"] if item.get("requirement") else "" for item in assessments).lower()
    # Requirement objects are returned as a sibling list; also check there.
    req_texts = " ".join(r["text"] for r in body["application"]["requirements"]).lower()
    assert "python" in req_texts or "python" in texts
    # Kubernetes should not be invented as met.
    for item in assessments:
        text = (item["requirement"]["text"] if item.get("requirement") else "").lower()
        if "kubernetes" in text:
            assert item["status"] != "met" or quote_in_text(item["evidence_quote"], facts)


def test_analyze_requires_a_job_description(client):
    _register(client)
    created = client.post("/api/copilot/applications", json={"company": "Acme", "role": "Intern"})
    app_id = created.json()["id"]
    assert client.post(f"/api/copilot/applications/{app_id}/analyze", json={}).status_code == 422
