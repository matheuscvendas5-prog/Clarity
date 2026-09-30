def test_whatsapp_analysis_text_fallback(authenticated_client):
    response = authenticated_client.post("/analysis/whatsapp", data={"conversation_text": "Oi, vou conversar com meu sócio e te retorno."})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["key_excerpt"]
    assert data["tactic"]
    assert len(data["suggested_messages"]) == 3
    assert all(data["suggested_messages"])
    assert data["next_step"]
