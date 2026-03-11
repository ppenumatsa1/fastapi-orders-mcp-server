# MCP Inspector Setup

This project mounts a FastMCP server into FastAPI at /mcp.

## Prerequisites

1. Activate the virtual environment.
2. Install dependencies.
3. Start backing services if needed.

```bash
source .venv/bin/activate
make deps
make up
```

## Run the API with MCP

```bash
make mcp-run
```

MCP endpoint: http://localhost:8000/mcp
Health endpoint: http://localhost:8000/health

## Inspector Notes

Use browser-based MCP Inspector against the MCP endpoint.

If REQUIRE_AUTH=true, include an Authorization header with a valid Entra bearer token that has Orders.Read.

## Validation Checklist

1. tools/list shows orders_list and orders_get.
2. resources/list shows order_resource and orders_list_resource.
3. prompts/list shows orders_read_workflow.
4. Unauthorized requests fail with authentication_error when auth is enabled.
5. Authorized read requests succeed and return order payloads.
