import httpx
import pytest

from dataestur import APIError, InvalidParameterError


def test_retries_transient_errors(client, api):
    route = api.get("/FRONTUR_DL").mock(
        side_effect=[httpx.Response(504), httpx.Response(504), httpx.Response(200, content=b"ok")]
    )
    assert client.request("FRONTUR_DL").content == b"ok"
    assert route.call_count == 3


def test_gives_up_after_max_retries(client, api):
    route = api.get("/FRONTUR_DL").mock(return_value=httpx.Response(504, text="Gateway Time-out"))
    with pytest.raises(APIError) as exc:
        client.request("FRONTUR_DL")
    assert exc.value.status_code == 504
    assert route.call_count == 3


def test_retries_network_errors(client, api):
    route = api.get("/FRONTUR_DL").mock(
        side_effect=[httpx.ConnectTimeout("slow"), httpx.Response(200, content=b"ok")]
    )
    assert client.request("FRONTUR_DL").content == b"ok"
    assert route.call_count == 2


@pytest.mark.parametrize(
    "message",
    ["Invalid parameters in the query string or body.", "You must select a value for ccaa!"],
)
def test_parameter_errors_are_not_retried(client, api, message):
    route = api.get("/IPC_CCAA_DL").mock(return_value=httpx.Response(500, text=message))
    with pytest.raises(InvalidParameterError, match=message[:20]):
        client.request("IPC_CCAA_DL")
    assert route.call_count == 1


def test_client_errors_are_not_retried(client, api):
    route = api.get("/FRONTUR_DL").mock(return_value=httpx.Response(404, text="Not found"))
    with pytest.raises(APIError) as exc:
        client.request("FRONTUR_DL")
    assert exc.value.status_code == 404
    assert route.call_count == 1


def test_query_encoding(client, api):
    route = api.get("/FRONTUR_DL").mock(return_value=httpx.Response(200))
    client.request("FRONTUR_DL", params={"desde (año)": 2024, "CCAA de destino": "Cataluña"})
    url = route.calls.last.request.url
    assert url.params["desde (año)"] == "2024"
    assert url.params["CCAA de destino"] == "Cataluña"
    assert "desde+%28a%C3%B1o%29=2024" in str(url)


def test_api_key_header(monkeypatch, api):
    from dataestur import DataesturClient

    monkeypatch.setenv("DATAESTUR_API_KEY", "secret")
    route = api.get("/X_DL").mock(return_value=httpx.Response(200))
    with DataesturClient() as c:
        c.request("X_DL")
    assert route.calls.last.request.headers["Ocp-Apim-Subscription-Key"] == "secret"
