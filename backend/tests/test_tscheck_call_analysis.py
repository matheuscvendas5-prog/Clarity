def test_call_analysis_transcript_fallback(authenticated_client):
    response = authenticated_client.post("/analysis/call", data={"transcript": "Cliente quer avaliar o investimento e pediu retorno amanhã."})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["transcript"].startswith("Cliente quer")
    assert data["summary"]
    assert len(data["missing_points"]) >= 3
    assert data["next_step"]
    assert data["interest_level"] in {"alto", "médio", "baixo"}
