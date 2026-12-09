from docsearch.mcp_server import handle_message


def test_ping_returns_empty_result_with_same_id():
    response = handle_message({"jsonrpc": "2.0", "id": 7, "method": "ping"}, index=None)
    assert response == {"jsonrpc": "2.0", "id": 7, "result": {}}


def test_ping_with_params_and_string_id():
    response = handle_message(
        {"jsonrpc": "2.0", "id": "abc", "method": "ping", "params": {}}, index=None
    )
    assert response == {"jsonrpc": "2.0", "id": "abc", "result": {}}


def test_initialized_notification_returns_none():
    message = {"jsonrpc": "2.0", "method": "notifications/initialized"}
    assert handle_message(message, index=None) is None
