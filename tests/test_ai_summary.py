from unittest.mock import MagicMock

import pytest
from google.genai import errors

from src import ai_summary, queries


@pytest.fixture
def payload(db):
    return ai_summary.build_payload(queries.run_all(db, min_orders=1))


def fake(monkeypatch, reply=None, error=None):
    client = MagicMock()
    if error:
        client.models.generate_content.side_effect = error
    else:
        client.models.generate_content.return_value.text = reply
    monkeypatch.setattr(ai_summary.genai, "Client", lambda **kwargs: client)


def test_good_reply_with_numbering(payload, monkeypatch):
    fake(monkeypatch, "1. 60% of 5 orders were late.\n2. Average delay was 17 days.\n3. R$580 affected.")
    assert ai_summary.summarize(payload, "k", "m")[2] is True


def test_invented_number_rejected(payload, monkeypatch):
    fake(monkeypatch, "- 73% of orders were late.")
    text, message, used = ai_summary.summarize(payload, "k", "m")
    assert not used and "not in the data" in message and "60.0%" in text


@pytest.mark.parametrize("error", [
    errors.APIError(401, {}), errors.APIError(404, {}), errors.APIError(429, {}),
    errors.APIError(500, {}), TimeoutError("t"), ConnectionError("c"), RuntimeError("x"),
])
def test_failures_fall_back(payload, monkeypatch, error):
    fake(monkeypatch, error=error)
    text, message, used = ai_summary.summarize(payload, "k", "m")
    assert not used and text.startswith("-") and message


def test_empty_reply_and_no_key(payload, monkeypatch):
    fake(monkeypatch, "")
    assert ai_summary.summarize(payload, "k", "m")[2] is False
    assert ai_summary.summarize(payload, "", "")[2] is False


def test_payload_has_no_ids(payload):
    assert "O1" not in str(payload) and "S1" not in str(payload)
