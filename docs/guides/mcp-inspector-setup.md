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

MCP endpoint: http://localhost:8000/mcp/
Health endpoint: http://localhost:8000/health

## Inspector Notes

Use browser-based MCP Inspector against the MCP endpoint.

If REQUIRE_AUTH=true, include an Authorization header with a valid Entra bearer token that has Orders.Read.

For local CLI validation, run:

```bash
npx -y @modelcontextprotocol/inspector --cli --transport http --method tools/list http://127.0.0.1:8000/mcp/
npx -y @modelcontextprotocol/inspector --cli --transport http --method prompts/list http://127.0.0.1:8000/mcp/
npx -y @modelcontextprotocol/inspector --cli --transport http --method resources/templates/list http://127.0.0.1:8000/mcp/
```

Troubleshooting notes:

1. `406 Not Acceptable` from raw browser/curl probes is expected for non-MCP requests.
2. Use an MCP-aware client (Inspector CLI or FastMCP client) to validate endpoint behavior.
3. If browser Inspector shows fetch/auth failures, verify Authorization header and token scope (`Orders.Read`).

## Validation Checklist

1. tools/list shows orders_list and orders_get_by_number.
2. resources/list shows order_by_number_resource and orders_list_resource.
3. prompts/list shows orders_read_workflow.
4. Unauthorized requests fail with authentication_error when auth is enabled.
5. Authorized read requests succeed and return order payloads.
