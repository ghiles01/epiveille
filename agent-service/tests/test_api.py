from tests.conftest import TOKEN

QUESTION = {"conversationId": "c1", "question": "Bonjour", "role": "USER"}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_chat_refuse_sans_jeton(client):
    assert client.post("/chat", json=QUESTION).status_code == 401


def test_chat_pas_encore_code_renvoie_501(client):
    response = client.post("/chat", json=QUESTION, headers={"X-Internal-Token": TOKEN})
    assert response.status_code == 501
    assert "T13" in response.json()["detail"]
