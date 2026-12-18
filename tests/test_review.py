def test_review_is_persistent_and_separate(api_client):
    from tracepilot import main
    with main.Session.begin() as db:
        db.add(main.Investigation(id="demo", service="checkout", problem="Test",
                                  status="completed", report={"summary": "Original"}))

    for verdict in ("supported", "needs_revision"):
        response = api_client.put("/investigations/demo/review", json={"verdict": verdict, "note": " Test "})
        assert response.status_code == 200
        record = api_client.get("/investigations/demo").json()
        assert record["review"]["verdict"] == verdict
        assert record["review"]["note"] == "Test"
        assert record["report"] == {"summary": "Original"}


def test_review_rejects_invalid_or_missing_reports(api_client):
    body = {"verdict": "supported"}
    assert api_client.put("/investigations/missing/review", json=body).status_code == 404
    record = api_client.post("/investigations", json={"service":"checkout", "problem":"Test"}).json()
    url = f"/investigations/{record['id']}/review"
    assert api_client.put(url, json=body).status_code == 409
    assert api_client.put(url, json={"verdict":"invalid"}).status_code == 422
