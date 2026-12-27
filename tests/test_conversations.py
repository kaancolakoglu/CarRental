import uuid

import pytest

from assistant.main import FIXED_REPLY


@pytest.mark.parametrize(
    "body",
    [
        {"channel": "web_chat"},
        {"channel": "whatsapp", "phone": "+905551234567"},
    ],
)
def test_start_conversation(client, db, body):
    response = client.post("/conversations", json=body)

    assert response.status_code == 201
    assert uuid.UUID(response.json()["id"])
    assert response.json()["status"] == "open"
    stored = db.execute(
        "select channel, phone from conversations where id = %s", (response.json()["id"],)
    ).fetchone()
    assert stored == (body["channel"], body.get("phone"))


def test_unknown_channel_is_rejected(client):
    response = client.post("/conversations", json={"channel": "fax"})

    assert response.status_code == 422


def test_send_message_returns_the_fixed_reply(client):
    conversation_id = client.post("/conversations", json={"channel": "web_chat"}).json()["id"]

    response = client.post(f"/conversations/{conversation_id}/messages", json={"text": "Merhaba"})

    assert response.status_code == 200
    assert response.json()["reply"] == FIXED_REPLY
    assert response.json()["status"] == "open"


def test_empty_text_is_rejected(client):
    conversation_id = client.post("/conversations", json={"channel": "web_chat"}).json()["id"]

    response = client.post(f"/conversations/{conversation_id}/messages", json={"text": ""})

    assert response.status_code == 422


def test_nul_character_is_rejected(client):
    conversation_id = client.post("/conversations", json={"channel": "web_chat"}).json()["id"]

    message = client.post(f"/conversations/{conversation_id}/messages", json={"text": "a\x00b"})
    started = client.post("/conversations", json={"channel": "whatsapp", "phone": "\x00"})

    assert message.status_code == 422
    assert started.status_code == 422


def test_multiline_text_is_accepted(client):
    conversation_id = client.post("/conversations", json={"channel": "web_chat"}).json()["id"]

    response = client.post(f"/conversations/{conversation_id}/messages", json={"text": "a\nb\n"})

    assert response.status_code == 200


def test_lost_database_connections_are_replaced(client, db):
    conversation_id = client.post("/conversations", json={"channel": "web_chat"}).json()["id"]
    db.execute(
        "select pg_terminate_backend(pid) from pg_stat_activity"
        " where datname = current_database() and pid <> pg_backend_pid()"
    )

    response = client.get(f"/conversations/{conversation_id}")

    assert response.status_code == 200


def test_get_conversation_returns_history_in_order(client):
    conversation_id = client.post(
        "/conversations", json={"channel": "whatsapp", "phone": "+905551234567"}
    ).json()["id"]
    client.post(f"/conversations/{conversation_id}/messages", json={"text": "Merhaba"})
    client.post(f"/conversations/{conversation_id}/messages", json={"text": "Hello"})

    response = client.get(f"/conversations/{conversation_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == conversation_id
    assert body["channel"] == "whatsapp"
    assert body["status"] == "open"
    assert "phone" not in body
    assert [(m["role"], m["text"]) for m in body["messages"]] == [
        ("customer", "Merhaba"),
        ("assistant", FIXED_REPLY),
        ("customer", "Hello"),
        ("assistant", FIXED_REPLY),
    ]
    assert all(m["created_at"] for m in body["messages"])


def test_unknown_conversation_is_not_found(client):
    unknown = uuid.uuid4()

    sent = client.post(f"/conversations/{unknown}/messages", json={"text": "Merhaba"})
    fetched = client.get(f"/conversations/{unknown}")

    assert sent.status_code == 404
    assert fetched.status_code == 404


def test_two_conversations_do_not_share_history(client):
    first = client.post("/conversations", json={"channel": "web_chat"}).json()["id"]
    second = client.post("/conversations", json={"channel": "web_chat"}).json()["id"]

    client.post(f"/conversations/{first}/messages", json={"text": "only for the first"})

    assert client.get(f"/conversations/{second}").json()["messages"] == []
    assert len(client.get(f"/conversations/{first}").json()["messages"]) == 2
