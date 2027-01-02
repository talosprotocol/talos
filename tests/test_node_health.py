"""Exercise the registry health response on both WebSocket server APIs."""

import asyncio
from http import HTTPStatus
from types import SimpleNamespace
from unittest.mock import Mock

from src.server.registry import RegistryServer


def test_process_request_modern_websockets():
    server = RegistryServer()
    connection = Mock()
    request = SimpleNamespace(path="/healthz")
    response = asyncio.run(server._process_request(connection, request))
    connection.respond.assert_called_once_with(HTTPStatus.OK, "OK\n")
    assert response is connection.respond.return_value


def test_process_request_legacy_websockets():
    server = RegistryServer()
    response = asyncio.run(server._process_request("/healthz", {}))
    assert response == (HTTPStatus.OK, [], b"OK\n")


def test_non_health_requests_continue_handshake():
    server = RegistryServer()
    connection = Mock()
    request = SimpleNamespace(path="/")
    assert asyncio.run(server._process_request(connection, request)) is None
    connection.respond.assert_not_called()
