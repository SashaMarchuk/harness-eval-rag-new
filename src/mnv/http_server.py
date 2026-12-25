"""Shared MCP service with a fresh catalog snapshot for every HTTP request."""

from asyncio import to_thread
from contextlib import asynccontextmanager
from re import fullmatch

from fastapi import FastAPI, Request, Response
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import ValidationError

from mnv.catalog_keys import authenticate
from mnv.config import Config, ServerSettings
from mnv.find import StoreRef, resolve_stores
from mnv.mcp_describe import register_describe
from mnv.mcp_fetch import register_get
from mnv.mcp_search import register_search


class SharedServer(MCPServer):
    async def call_tool(self, name, arguments, context=None):
        if name not in {"describe", "search", "get"}:
            raise ToolError("unknown tool: choose a tool returned by tools/list")
        try:
            return await super().call_tool(name, arguments, context)
        except ToolError as exc:
            # SDK validation messages include the rejected input, even for nested values.
            if isinstance(exc.__cause__, ValidationError):
                raise ToolError("invalid: check the argument types in tools/list") from None
            raise


def request_stores(ctx: Context) -> tuple[StoreRef, ...]:
    return ctx.request_context.request.state.stores


def _unauthorized() -> Response:
    return Response(status_code=401, headers={"WWW-Authenticate": "Bearer"})


def _allowed(request: Request, settings: ServerSettings) -> bool:
    hosts = request.headers.getlist("host")
    origins = request.headers.getlist("origin")
    if len(hosts) != 1 or (origins and (len(origins) != 1 or origins[0] not in settings.allowed_origins)):
        return False
    host = hosts[0].lower()
    for entry in settings.allowed_hosts:
        pattern = entry.lower()
        if not pattern.endswith(":*"):
            if host == pattern:
                return True
            continue
        base = pattern[:-2]
        if host == base:
            return True
        name, _, port = host.rpartition(":")
        if name == base and fullmatch("[0-9]{1,5}", port) and 1 <= int(port) <= 65535:
            return True
    return False


def create_app(config: Config) -> FastAPI:
    server = SharedServer("mnv")
    register_describe(server, request_stores, config, single_store=False)
    register_search(server, request_stores, config)
    register_get(server, request_stores, config)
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
        if not _allowed(request, config.server):
            return Response(status_code=403)
        request.state.stores = tuple(resolve_stores(config, collections=names)) if names else ()
        # The SDK binds sessions to the principal and releases ownership on termination.
        request.scope["user"] = AuthenticatedUser(
            AccessToken(token="", client_id="mnv", subject=identity.user, scopes=[])
        )
        return await call_next(request)

    app.mount("/", transport)
    return app
