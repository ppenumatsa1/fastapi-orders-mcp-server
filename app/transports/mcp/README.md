# MCP Transport Setup (Orders)

This folder contains the FastMCP transport layer that exposes a curated, read-only Orders interface for agents.

It does not replace the REST API. It mounts alongside the API at `/mcp` and reuses existing app-level security, telemetry, logging, and exception patterns.

For project-wide setup and deployment details, see the main guide: [README.md](../../../README.md).

## Why This Exists

- Expose Orders to agents using MCP while keeping domain logic unchanged.
- Reuse existing Entra auth validation and role semantics.
- Keep protocol-specific code isolated from API/domain layers.

## High-Level Architecture

```text
                    +-------------------------------+
                    |       FastAPI App (main)      |
                    |      app/main.py mounts MCP   |
                    +-------------------------------+
                              |                |
                              | /api/v1        | /mcp
                              v                v
                 +------------------+   +----------------------+
                 | REST Routers     |   | FastMCP ASGI App     |
                 | app/api/v1/...   |   | app/transports/mcp   |
                 +------------------+   +----------------------+
                                                |
                                                v
                                  +-----------------------------+
                                  | EntraBearerMiddleware       |
                                  | (Bearer token validation)   |
                                  +-----------------------------+
                                                |
                                                v
                                  +-----------------------------+
                                  | Auth checks (roles)         |
                                  | Orders.Read / implications  |
                                  +-----------------------------+
                                                |
                    +---------------------------+---------------------------+
                    |                           |                           |
                    v                           v                           v
            +---------------+          +----------------+           +----------------+
            | MCP Tools     |          | MCP Resources  |           | MCP Prompts    |
            | orders_list   |          | orders://...   |           | guidance       |
            | orders_get    |          | snapshots      |           | text           |
            +---------------+          +----------------+           +----------------+
                    |                           |                           |
                    +-------------+-------------+---------------------------+
                                  |
                                  v
                         +-------------------+
                         | OrderService      |
                         | app/modules/orders|
                         +-------------------+
                                  |
                                  v
                         +-------------------+
                         | DB via SQLAlchemy |
                         +-------------------+
```

## Request Flow

1. Client calls MCP endpoint at `/mcp`.
2. [auth.py](auth.py) middleware validates bearer token using core security validator.
3. Auth context is stored for request scope and role checks are applied.
4. MCP component runs:

- Tool from [tools/orders_tools.py](tools/orders_tools.py), or
- Resource from [resources/orders_resources.py](resources/orders_resources.py), or
- Prompt from [prompts/orders_prompts.py](prompts/orders_prompts.py)

5. Component calls `OrderService` (no repository direct access in transport).
6. Mapper and error adapter normalize output and failures:

- [mapper.py](mapper.py)
- [errors.py](errors.py)

7. Business telemetry events are emitted through existing observability helpers.

## What Was Implemented Here

- Server composition and component registration: [server.py](server.py)
- ASGI app creation for mounting under FastAPI: [asgi.py](asgi.py)
- Auth bridge and role checks: [auth.py](auth.py)
- AppError to MCP error mapping: [errors.py](errors.py)
- Payload mapping helpers: [mapper.py](mapper.py)
- Read-only tools: [tools/orders_tools.py](tools/orders_tools.py)
- Read-only resources: [resources/orders_resources.py](resources/orders_resources.py)
- Agent guidance prompt: [prompts/orders_prompts.py](prompts/orders_prompts.py)

## Run and Validate

- Start app with mounted MCP endpoint:

```bash
make mcp-run
```

- Run MCP-focused tests:

```bash
make mcp-test
```

- Inspector workflow:

See [docs/guides/mcp-inspector-setup.md](../../../docs/guides/mcp-inspector-setup.md).

- Inspector CLI verification commands:

```bash
npx -y @modelcontextprotocol/inspector --cli --transport http --method tools/list http://127.0.0.1:8000/mcp/
npx -y @modelcontextprotocol/inspector --cli --transport http --method prompts/list http://127.0.0.1:8000/mcp/
npx -y @modelcontextprotocol/inspector --cli --transport http --method resources/templates/list http://127.0.0.1:8000/mcp/
```
