import logging
import time
import uuid

import assistant.main
import assistant.steps


def start(client):
    return client.post("/conversations", json={"channel": "web_chat"}).json()["id"]


def steps_of(db, conversation_id):
    return db.execute(
        "select trace_id, name, ok, error, duration_ms from steps"
        " where conversation_id = %s order by id",
        (conversation_id,),
    ).fetchall()


def test_every_response_carries_a_trace_id(client):
    created = client.post("/conversations", json={"channel": "web_chat"})
    not_found = client.get(f"/conversations/{uuid.uuid4()}")
    invalid = client.post("/conversations", json={"channel": "fax"})

    assert created.status_code == 201
    assert not_found.status_code == 404
    assert invalid.status_code == 422
    trace_ids = {
        response.headers["X-Trace-Id"] for response in (created, not_found, invalid)
    }
    assert len(trace_ids) == 3
    assert all(uuid.UUID(trace_id) for trace_id in trace_ids)


def test_reply_carries_the_trace_id_of_its_response(client):
    conversation_id = start(client)

    response = client.post(f"/conversations/{conversation_id}/messages", json={"text": "Merhaba"})

    assert response.json()["trace_id"] == response.headers["X-Trace-Id"]


def test_a_message_writes_one_step(client, db, monkeypatch):
    conversation_id = start(client)

    def slow_reply():
        time.sleep(0.02)
        return "reply"

    monkeypatch.setattr(assistant.main, "fixed_reply", slow_reply)

    response = client.post(f"/conversations/{conversation_id}/messages", json={"text": "Merhaba"})

    [(trace_id, name, ok, error, duration_ms)] = steps_of(db, conversation_id)
    assert str(trace_id) == response.headers["X-Trace-Id"]
    assert name == "fixed_reply"
    assert ok is True
    assert error is None
    assert duration_ms >= 20


def test_a_failing_step_is_recorded_without_its_message(client, db, monkeypatch, caplog):
    conversation_id = start(client)
    customer_text = "call me on +905551234567"

    def fail():
        raise RuntimeError(customer_text)

    monkeypatch.setattr(assistant.main, "fixed_reply", fail)

    with caplog.at_level(logging.INFO):
        response = client.post(
            f"/conversations/{conversation_id}/messages", json={"text": "Merhaba"}
        )

    assert response.status_code == 500
    [(trace_id, name, ok, error, _)] = steps_of(db, conversation_id)
    assert str(trace_id) == response.headers["X-Trace-Id"]
    assert name == "fixed_reply"
    assert ok is False
    assert error == "RuntimeError"
    assert response.headers["X-Trace-Id"] in caplog.text
    assert "RuntimeError" in caplog.text
    assert customer_text not in caplog.text
    assert customer_text not in response.text
    assert client.get(f"/conversations/{conversation_id}").json()["messages"] == []


def test_both_errors_are_logged_when_the_step_row_fails_too(client, monkeypatch, caplog):
    conversation_id = start(client)

    def fail():
        raise KeyError("first")

    async def fail_to_write(*args):
        raise ConnectionError("second")

    monkeypatch.setattr(assistant.main, "fixed_reply", fail)
    monkeypatch.setattr(assistant.steps, "_write", fail_to_write)

    response = client.post(f"/conversations/{conversation_id}/messages", json={"text": "Merhaba"})

    assert response.status_code == 500
    assert "error=KeyError" in caplog.text
    assert "error=ConnectionError" in caplog.text
