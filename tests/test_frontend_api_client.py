from frontend.services.api_client import APIClient


def test_api_client_uses_configurable_base_url_and_bearer_token():
    client = APIClient(base_url="http://example.test/", token="abc")
    assert client.base_url == "http://example.test"
    assert client._headers() == {"Authorization": "Bearer abc"}


def test_api_client_uses_environment_backend_url(monkeypatch):
    monkeypatch.setenv("MEDIRAG_API_URL", "https://render.example.test/")
    client = APIClient()
    assert client.base_url == "https://render.example.test"
