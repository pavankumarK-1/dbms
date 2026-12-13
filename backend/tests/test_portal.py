"""
Tests for BANKCORE Frontend Portal Endpoint.
Verifies that the static React application is mounted and served at /portal and /dashboard.
"""

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_portal_endpoint_returns_html():
    response = client.get("/portal")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "BANKCORE" in response.text
    assert "React" in response.text or "ReactDOM" in response.text

def test_dashboard_endpoint_returns_html():
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

def test_root_endpoint_includes_portal_link():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["frontend_portal"] == "/portal"
