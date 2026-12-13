from subprocess import CompletedProcess
from unittest.mock import Mock, patch

import pytest
import requests

from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient


@pytest.mark.parametrize(
    ("operation", "args", "path", "payload"),
    [
        (
            "register",
            ("demo", "sample"),
            "/register",
            {"login": "demo", "password": "sample"},
        ),
        (
            "login",
            ("demo", "sample"),
            "/login",
            {"login": "demo", "password": "sample"},
        ),
        ("logout", ("demo", 7), "/account/logout", {"login": "demo", "session": 7}),
        (
            "withdraw",
            ("demo", 7, 2.0),
            "/account/withdraw",
            {"login": "demo", "session": 7, "amount": 2.0},
        ),
        (
            "deposit",
            ("demo", 7, 2.0),
            "/account/deposit",
            {"login": "demo", "session": 7, "amount": 2.0},
        ),
        (
            "get_balance",
            ("demo", 7),
            "/account/balance",
            {"login": "demo", "session": 7},
        ),
    ],
)
def test_requests_use_timeout_and_default_tls(operation, args, path, payload):
    client = ApiClient("https://example.test/")
    with patch("requests.post", return_value=Mock(text="0")) as post:
        response = getattr(client, operation)(*args)
    post.assert_called_once_with(
        f"https://example.test{path}", json=payload, timeout=10
    )
    assert response.code == OperationResponse.SUCCEED


def test_timeout_has_connection_error_code():
    client = ApiClient("https://example.test")
    with patch("requests.post", side_effect=requests.Timeout("test timeout")):
        response = client.get_balance("demo", 7)
    assert response.code == OperationResponse.CONNECTION_ERROR


def test_ping_checks_host_and_retries_without_an_interpreter():
    client = ApiClient("https://example.test")
    with (
        patch("shutil.which", return_value="/usr/bin/ping"),
        patch(
            "subprocess.run",
            side_effect=(CompletedProcess([], 1), CompletedProcess([], 0)),
        ) as run,
    ):
        assert not client.ping("-option", 2)
        run.assert_not_called()
        assert client.ping("example.test", 2)
        assert run.call_count == 2
        for call in run.call_args_list:
            command = call.args[0]
            assert command == ["/usr/bin/ping", command[1], "1", "example.test"]
            assert call.kwargs["timeout"] == 5
            assert not call.kwargs.get("shell")


def test_nested_response_with_text_round_trips():
    response = OperationResponse.from_string("4|3|5|1|details|with separator")
    assert isinstance(response.body, OperationResponse)
    assert response.body.body == "details|with separator"
    assert response.to_result_string() == "4|3|5|1|details|with separator"
    assert (
        str(response) == "INCORRECT RESPONCE[UNDEFINED ERROR[details|with separator]]"
    )
