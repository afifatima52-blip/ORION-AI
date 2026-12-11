def test_home_api(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["project"] == "ORION AI"
    assert response.json()["status"] == "Running"


def test_health_check_api(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["project"] == "ORION AI"
    assert response.json()["message"] == "All systems operational"