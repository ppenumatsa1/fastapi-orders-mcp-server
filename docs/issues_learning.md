# Issues and Learnings

## 1) Local migrations appeared "stuck" before even touching Alembic

- Symptom:
  - `make setup`/`make migrate` took a long time and looked hung before migration output appeared.
- Root cause:
  - `infra/scripts/run_migrations.sh` always attempted `azd env get-values`, which can block in local/non-azd contexts.
- Fix:
  - Updated `infra/scripts/run_migrations.sh` to only read azd env values when `AZURE_ENV_NAME` is explicitly set.
- Learning:
  - Keep local migration paths independent from azd/interactive cloud lookups unless explicitly running an Azure flow.

## 2) Container/network drift caused local DB connectivity failures

- Symptom:
  - Postgres container showed as running, but migrations failed with connection errors to `localhost:5432` or host resolution issues.
- Root cause:
  - Docker state drift (container/network mismatch) after repeated compose operations and prior port conflicts.
- Fix:
  - Recreated stack cleanly (`docker compose down`, then `up`) and, when needed, reset volumes (`down -v`) for a known-good state.
- Learning:
  - When connectivity behavior does not match container status, validate network attachments and reset compose state before deeper debugging.

## 3) Container-side migration/seed paths were brittle for host networking assumptions

- Symptom:
  - Host-side migrate/seed worked inconsistently depending on runtime networking.
- Root cause:
  - Make targets assumed host DB reachability while API runtime expected compose-internal hostnames.
- Fix:
  - Updated `Makefile` targets so `migrate` and `seed` execute inside the running `api` container when available.
- Learning:
  - For compose-first projects, run DB-affecting automation from the service container to avoid host/network drift.

## 4) Realistic Orders schema introduced new runtime dependency (`EmailStr`)

- Symptom:
  - `make migrate` failed inside container with `ImportError: email-validator is not installed`.
- Root cause:
  - New schemas used `EmailStr` but `email-validator` was not in project dependencies.
- Fix:
  - Added `email-validator==2.2.0` to `pyproject.toml` and rebuilt image (`make up-build`).
- Learning:
  - Any schema/type upgrade should include a dependency audit and container rebuild validation.

## 5) Seed script failed after schema hardening (`placed_at` required)

- Symptom:
  - `make seed` failed with `NotNullViolationError` on `orders.placed_at`.
- Root cause:
  - New realistic schema made `placed_at` non-null, but seed payloads omitted it.
- Fix:
  - Updated `scripts/seed_data.py` to provide `placed_at` and prevented accidental payload mutation while iterating sample data.
- Learning:
  - When a required column is introduced, update migration + ORM + seed payloads as one atomic change.

## 6) Existing DB state drifted from new schema after Orders refactor

- Symptom:
  - Deployment/local seed queries failed with `column orders.order_number does not exist`.
- Root cause:
  - Existing database had old `orders` shape while Alembic revision id remained logically "already applied" for that environment.
- Fix:
  - Reset local volume (`docker compose down -v`) and reran `make up`, `make migrate`, `make seed`.
- Learning:
  - For breaking schema redesign in dev, either create a forward migration path from old schema or explicitly document/reset the local DB.

## 7) Azure provision blocked by required PostgreSQL Entra admin metadata

- Symptom:
  - `azd provision` failed in preprovision hook with message requiring `POSTGRES_ENTRA_ADMIN_OBJECT_ID` and `POSTGRES_ENTRA_ADMIN_NAME`.
- Root cause:
  - Hook enforces explicit Entra admin identity for PostgreSQL but values were missing in new azd env.
- Fix:
  - Set required values in azd env and reran provision:
    - `POSTGRES_ENTRA_ADMIN_OBJECT_ID`
    - `POSTGRES_ENTRA_ADMIN_NAME`
- Learning:
  - New azd environments must be bootstrapped with mandatory identity values before first provision.

## 8) Observability suite can fail immediately after deployment due to ingestion delay

- Symptom:
  - First run of `scripts/kusto/run-observability-suite.sh` failed validation (`requests/dependencies/customMetrics` counts too low).
- Root cause:
  - Application Insights ingestion lag after deploy and smoke traffic.
- Fix:
  - Waited and reran the suite; validation passed on retry.
- Learning:
  - Post-deploy observability checks should allow a retry window (for example 30-90s) before declaring failure.

## Current Snapshot (validated)

- Realistic Orders schema implemented (`orders` + `order_items`) with API/service/repository/tests updated.
- Local recovery path validated:
  - `docker compose down -v`
  - `make up`
  - `make migrate`
  - `make seed`
  - `./scripts/verify_deployment.sh --env local`
- Azure workflow validated in order:
  - `azd env new dev`
  - `azd provision --preview`
  - `azd provision`
  - `azd deploy`
  - `verify_deployment.sh --base-url <aca-url>`
  - `scripts/kusto/run-observability-suite.sh` (passed after retry delay)
- Quality gates currently pass:
  - `./scripts/lint.sh`
  - `pytest -q` (`24` tests)

## 9) MCP endpoint behavior with plain curl can look like a failure

- Symptom:
  - `curl http://localhost:8000/mcp/` returned `406 Not Acceptable`.
- Root cause:
  - MCP HTTP endpoint requires protocol-appropriate request/accept headers and JSON-RPC payloads; plain browser/curl GET is not a valid MCP interaction.
- Fix:
  - Verified with MCP-aware clients:
    - `fastmcp.client.Client("http://127.0.0.1:8000/mcp/")`
    - MCP Inspector CLI commands (`tools/list`, `prompts/list`, `resources/templates/list`).
- Learning:
  - Treat `406` on raw HTTP probes as expected for MCP endpoints; validate with MCP clients, not generic curl checks.

## 10) Docker image rebuild required after adding MCP dependencies

- Symptom:
  - API container crashed with `ModuleNotFoundError: No module named 'fastmcp'` after MCP code changes.
- Root cause:
  - Compose container was running an older image built before dependency updates.
- Fix:
  - Rebuilt and recreated with `make up-build`.
- Learning:
  - Any dependency addition in `pyproject.toml` must be followed by container rebuild in compose-first workflows.

## 11) FastMCP introduced dependency pin conflicts in container build

- Symptom:
  - `make up-build` failed with pip resolution errors.
- Root cause:
  - Pinned versions were incompatible with FastMCP transitive requirements:
    - `python-dotenv==1.0.1` conflicted with FastMCP (`>=1.1.0`).
    - `pydantic-settings==2.3.4` conflicted with MCP SDK (`>=2.5.2`).
- Fix:
  - Updated pins in `pyproject.toml`:
    - `python-dotenv==1.2.2`
    - `pydantic-settings==2.13.1`
  - Re-ran editable install and rebuilt container image.
- Learning:
  - When introducing framework-level dependencies (like FastMCP), run both local and containerized dependency resolution checks before assuming runtime readiness.

## 12) Azure MCP verification failed with 401 despite valid token

- Symptom:
  - `./scripts/verify_deployment.sh --base-url <aca-url>` passed REST checks but failed MCP check with `401 Unauthorized` from `/mcp/`.
- Root cause:
  - In this FastMCP client version, passing `auth="Bearer <token>"` did not reliably inject the HTTP `Authorization` header for streamable HTTP in this flow.
- Fix:
  - Updated `scripts/verify_deployment.sh` MCP test block to use an explicit `httpx.Auth` implementation that sets `Authorization: Bearer <token>` on each request.
  - Re-ran verification against Azure endpoint; all 5 tests passed including MCP tool/resource/prompt checks.
- Learning:
  - For authenticated MCP validation in automation, prefer explicit header injection (`httpx.Auth`) over auth-string shortcuts.
