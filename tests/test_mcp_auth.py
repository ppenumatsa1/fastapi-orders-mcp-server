import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.security.models import AuthContext
from app.main import app


def _auth_enabled_settings() -> Settings:
    return Settings(
        REQUIRE_AUTH=True,
        ENTRA_TENANT_ID="test-tenant-id",
        ENTRA_API_AUDIENCE="api://test-api",
    )


@pytest.mark.asyncio
async def test_mcp_endpoint_requires_bearer_token(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr("app.transports.mcp.auth.get_settings", _auth_enabled_settings)

    response = await client.get("/mcp/")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_error"


@pytest.mark.asyncio
async def test_mcp_endpoint_accepts_valid_bearer_token(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr("app.transports.mcp.auth.get_settings", _auth_enabled_settings)

    def mock_validate_access_token(token: str, _settings: Settings) -> AuthContext:
        return AuthContext(
            is_authenticated=True,
            tenant_id="tenant",
            client_app_id="client",
            token_subject="subject",
            token_id="token-id",
            roles=["Orders.Read"],
        )

    monkeypatch.setattr(
        "app.transports.mcp.auth.validate_access_token",
        mock_validate_access_token,
    )

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get(
            "/mcp/",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code != 401
