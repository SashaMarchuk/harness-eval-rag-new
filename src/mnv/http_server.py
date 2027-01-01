"""Shared MCP service with a fresh catalog snapshot for every HTTP request."""

from asyncio import timeout, to_thread
from contextlib import asynccontextmanager
from dataclasses import asdict, replace
from re import fullmatch

import duckdb
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.requests import ClientDisconnect

from mnv.answer import build_answer
from mnv.audit import audit_request
from mnv.catalog_keys import authenticate
from mnv.config import Config, ConfigError, ServerSettings
from mnv.embeddings import ModelLoadError
from mnv.find import StoreRef, resolve_stores
from mnv.http_limits import RateWindow, bounded_error, bounded_result
from mnv.mcp_describe import register_describe
from mnv.mcp_fetch import register_get
from mnv.mcp_search import register_search
from mnv.path_checks import check_name
from mnv.providers import ProviderError
from mnv.read_budget import read_budget
from mnv.search import MAX_QUERY_CHARS
from mnv.store import ModeMismatch, StoreError

MAX_ASK_BYTES = 64 * 1024


class AskBody(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    question: str = Field(max_length=MAX_QUERY_CHARS)
    collections: list[str] = Field(default_factory=list, max_length=50)


def _uses_command(config: Config) -> bool:
    uses_classify = config.answer.rerank == "classify" or config.answer.support_check
    return config.models["answer"].provider == "command" or (
        uses_classify and config.models["classify"].provider == "command"
    )


async def _ask(request: Request, config: Config, *, allow_isolated_commands: bool) -> Response:
    try:
        with read_budget(config.limits.timeout_s, allow_isolated_commands=allow_isolated_commands) as budget:
            # Count actual bytes before copying each chunk, regardless of framing.
            data = bytearray()
            async with timeout(budget.remaining()):
                async for chunk in request.stream():
                    if len(chunk) > MAX_ASK_BYTES - len(data):
                        return Response(status_code=413)
                    data.extend(chunk)

            # Keep rejected input out of validation responses and the audit query.
            try:
                body = AskBody.model_validate_json(data)
                for name in body.collections:
                    check_name(name)
            except ValueError:
                return Response(status_code=400)
            if not body.question.strip() or any(not name.strip() for name in body.collections):
                return Response(status_code=400)

            state = request.state
            state.query = body.question
            stores = state.stores
            if "collections" in body.model_fields_set:
                state.requested_collections = body.collections
                selected = set(body.collections)
                stores = tuple(ref for ref in stores if ref.collection in selected)
            state.effective_collections = [ref.collection for ref in stores]
            if not allow_isolated_commands and _uses_command(config):
                return Response(status_code=503)
            # Apply the configured mode after filtering grants and requested collections.
            stores = tuple(replace(ref, mode=config.requested_mode) for ref in stores)
            async with timeout(budget.remaining()):
                result = await to_thread(build_answer, config, stores, body.question)
            budget.remaining()
        response = JSONResponse(result)
    except ClientDisconnect:
        return Response(status_code=400)
    except TimeoutError:
        return Response(status_code=504)
    except ModeMismatch as exc:
        return Response(str(exc.for_clients()), status_code=503, media_type="text/plain")
    except (ProviderError, StoreError, ModelLoadError, duckdb.Error, OSError, ValueError):
        return Response(status_code=503)
    state.result_count = len(result["claims"])
    return response


class SharedServer(MCPServer):
    def __init__(self, config, *, allow_isolated_commands: bool = False):
        super().__init__("mnv")
        self.config = config
        self.allow_isolated_commands = allow_isolated_commands

    async def call_tool(self, name, arguments, context=None):
        state = context.request_context.request.state
        request_id = context.request_context.request_id
        limits = self.config.limits
        state.tool_error = True
        state.tool = name if name in {"describe", "search", "get"} else "unknown"
        if self.config.audit.log_queries and name == "search":
            state.query = arguments.get("query")
        if state.tool == "unknown":
            return bounded_error("unknown tool: choose a tool returned by tools/list",
                                 request_id, limits.max_response_chars)
        try:
            with read_budget(limits.timeout_s, allow_isolated_commands=self.allow_isolated_commands) as budget:
                async with timeout(budget.remaining()):
                    result = await super().call_tool(name, arguments, context)
                data = result.structured_content
                if name == "describe":
                    data["limits"] = asdict(limits)
                result = bounded_result(data, limits, request_id, state)
                data = result.structured_content or {}
                state.result_count = len(data.get("results", data.get("collections", [])))
                if "item" in data:
                    state.result_count = 1
                budget.remaining()
                state.tool_error = False
                return result
        except TimeoutError:
            message = "timeout: narrow the request and retry"
        except ToolError as exc:
            # SDK validation messages include the rejected input, even for nested values.
            message = str(exc)
            if isinstance(exc.__cause__, TimeoutError):
                message = "timeout: narrow the request and retry"
            elif isinstance(exc.__cause__, ValidationError):
                message = "invalid: check the argument types in tools/list"
        return bounded_error(message, request_id, limits.max_response_chars)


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


def create_app(config: Config, *, allow_isolated_commands: bool = False) -> FastAPI:
    server = SharedServer(config, allow_isolated_commands=allow_isolated_commands)
    window = RateWindow(config.limits.requests_per_minute)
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
        if names is None:
            return _unauthorized()
        if not _allowed(request, config.server):
            return Response(status_code=403)
        if not window.admit(identity.key_id):
            return Response(status_code=429)
        try:
            request.state.stores = tuple(resolve_stores(config, collections=names)) if names else ()
        except ConfigError:
            return Response(status_code=503)
        # The SDK binds sessions to the principal and releases ownership on termination.
        request.scope["user"] = AuthenticatedUser(
            AccessToken(token="", client_id="mnv", subject=identity.user, scopes=[])
        )
        response = await call_next(request)
        # The SDK serializes tool exceptions separately from successful results.
        # A very small cap or a long JSON-RPC id can exhaust even the envelope.
        if hasattr(request.state, "tool"):
            length = int(response.headers.get("content-length", 0))
            limit = config.limits.max_response_chars
            if length > limit:
                # Content-Length counts bytes. Only decode responses that might exceed the cap.
                body = b"".join([chunk async for chunk in response.body_iterator])
                if len(body.decode("utf-8")) <= limit:
                    return Response(body, status_code=response.status_code, headers=response.headers)
                request.state.tool_error = True
                request.state.result_count = 0
                return Response(status_code=413)
        return response

    @app.middleware("http")
    async def audit(request: Request, call_next):
        return await audit_request(request, call_next, config)

    @app.post("/api/ask")
    async def ask(request: Request) -> Response:
        return await _ask(request, config, allow_isolated_commands=allow_isolated_commands)

    app.mount("/", transport)
    return app
