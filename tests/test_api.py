"""Offline checks using synthetic HTTP responses, never live API keys."""
import os
from unittest.mock import Mock

import pytest

from src import api


@pytest.fixture
def http(monkeypatch):
    monkeypatch.setenv("BLOCKSCOUT_API_KEY", "synthetic-test-only")
    monkeypatch.setattr(api.time, "sleep", Mock())
    get = Mock()
    monkeypatch.setattr(api.requests, "get", get)
    return get


def response(status, body=None):
    reply = Mock(status_code=status)
    reply.json.return_value = body
    return reply


@pytest.mark.parametrize("value", ["", "0x123", "0x" + "g" * 40, "../" + api.EXAMPLE])
def test_invalid_address(value, http):
    with pytest.raises(ValueError):
        api.fetch(value)
    http.assert_not_called()


def test_retry_and_throttle(http):
    http.side_effect = [response(429), response(503), response(200, {"data": []})]
    assert api.request(api.NETWORK, {}) == {"data": []}
    assert http.call_count == 3
    waits = [call.args[0] for call in api.time.sleep.call_args_list]
    assert len(waits) >= 5 and all(wait > 0 for wait in waits)


def test_timeout_redaction(http):
    http.side_effect = api.requests.Timeout("url?apikey=synthetic-test-only")
    with pytest.raises(RuntimeError) as error:
        api.request(api.BASE + api.EXAMPLE, {})
    assert "synthetic-test-only" not in str(error.value)
    assert http.call_count == 3


def test_do_not_retry_bad_request(http):
    http.return_value = response(400)
    with pytest.raises(RuntimeError, match="400"):
        api.request(api.NETWORK, {})
    http.assert_called_once()


def test_token_pagination(http):
    cursor = {"index": 4, "block_number": 100}
    event = {"transaction_hash": "example", "total": {"value": "123", "decimals": "6"}}
    http.side_effect = [
        response(200, {"items": [{**event, "log_index": 5}], "next_page_params": cursor}),
        response(200, {"items": [{**event, "log_index": 3}]}),
    ]
    rows, more = api.wallet_rows(api.EXAMPLE, token=True, pages=4)
    assert not more
    assert [row["log"] for row in rows] == [5, 3]
    assert http.call_args.kwargs["params"] == {
        "type": "ERC-20", "apikey": "synthetic-test-only", **cursor
    }


def test_cache(http, tmp_path_factory, monkeypatch):
    # Short path for Windows installations with MAX_PATH enabled.
    tmp_path = tmp_path_factory.mktemp("c")
    monkeypatch.setattr(api, "DATA", tmp_path)
    http.side_effect = [response(200, {"data": [{"asset": "eth"}]}),
                        response(200, {"items": []}), response(200, {"items": []})] * 4
    result = api.fetch(pages=1)
    assert result == api.fetch(" " + api.EXAMPLE.upper(), pages=1)
    assert http.call_count == 3
    assert "apikey" not in http.call_args_list[0].kwargs["params"]
    cache = next(tmp_path.glob("*.json"))
    assert "synthetic-test-only" not in cache.read_text(encoding="utf8")
    os.utime(cache, (1, 1))
    api.fetch(pages=1)
    assert http.call_count == 6
    api.fetch(pages=1, refresh=True)
    assert http.call_count == 9
    api.fetch(pages=2)
    assert http.call_count == 12
