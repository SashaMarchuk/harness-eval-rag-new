"""Shared MCP service with a fresh catalog snapshot for every HTTP request."""

from asyncio import to_thread
from contextlib import asynccontextmanager
from re import fullmatch

from fastapi import FastAPI, Request, Response
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from mnv.catalog_keys import authenticate
from mnv.config import Config
from mnv.find import StoreRef, resolve_stores
from mnv.mcp_describe import register_describe


def request_stores(ctx: Context) -> tuple[StoreRef, ...]:
    return ctx.request_context.request.state.stores


def _unauthorized() -> Response:
    return Response(status_code=401, headers={"WWW-Authenticate": "Bearer"})


def create_app(config: Config) -> FastAPI:
    server = MCPServer("mnv")
    register_describe(server, request_stores, config, single_store=False)
    transport = server.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        async with server.session_manager.run():
            yield

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        credentials = request.headers.getlist("authorization")
        if request.scope["query_string"] or len(credentials) != 1:
            return _unauthorized()
        scheme, _, key = credentials[0].partition(" ")
        if scheme.lower() != "bearer" or not fullmatch(r"mnv_[A-Za-z0-9_-]+", key):
            return _unauthorized()
        access = await to_thread(authenticate, config.data_dir, key, config.collections)
        if access is None:
            return _unauthorized()
        identity, names = access
        request.state.identity = identity
        request.state.stores = tuple(resolve_stores(config, collections=names)) if names else ()
        # The SDK binds sessions to the principal and releases ownership on termination.
        request.scope["user"] = AuthenticatedUser(
            AccessToken(token="", client_id="mnv", subject=identity.user, scopes=[])
        )
        return await call_next(request)

    app.mount("/", transport)
    return app
