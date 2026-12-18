def test_evidence_persists_and_reopens(api_client):
    api_client.post("/demo/demo/scenario", json={"scenario": "database_failure"})
    api_client.post("/demo/checkout")
    response = api_client.post("/investigations", json={"service": "checkout", "problem": "Checkout failed"})
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "collected"
    assert data["steps"][0]["result"]["database"] == "unreachable"
    assert "timed out" in data["steps"][1]["result"]["entries"][0]["message"]
    assert api_client.get("/investigations/" + data["id"]).json() == data
    assert api_client.get("/investigations").status_code == 200


def test_validation_and_missing_id(api_client):
    assert api_client.post("/investigations", json={"service": "bad", "problem": "x"}).status_code == 422
    assert api_client.post("/investigations", json={"service": "checkout", "problem": " "}).status_code == 422
    assert api_client.get("/investigations/missing").status_code == 404
