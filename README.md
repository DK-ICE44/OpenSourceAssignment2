# OpenSourceAssignment2

Comprehensive technical documentation for the FastAPI + LangGraph employee copilot project.

This README covers:
- Full architecture and request flow
- What every Python file does
- Function-by-function responsibilities
- API surface and role restrictions
- Setup and run commands for a different PC (Windows-focused, with Python compatibility notes)

## Table of Contents

- [1) Project Overview](#1-project-overview)
- [2) Architecture and Runtime Flow](#2-architecture-and-runtime-flow)
- [3) Setup On a Different PC](#3-setup-on-a-different-pc)
- [4) API Surface Summary](#4-api-surface-summary)
- [5) Full Python File Documentation](#5-full-python-file-documentation)
- [6) Data and State Locations](#6-data-and-state-locations)
- [7) Security and Access Model](#7-security-and-access-model)
- [8) Deployment Notes](#8-deployment-notes)
- [9) Quick Start (Minimal)](#9-quick-start-minimal)
- [10) Features and Capabilities](#10-features-and-capabilities)
- [11) Technology Choices and Rationale](#11-technology-choices-and-rationale)
- [12) Expected Directory Structure](#12-expected-directory-structure)
- [13) Prerequisites (Different PC)](#13-prerequisites-different-pc)
- [14) Cross-Platform Setup Commands](#14-cross-platform-setup-commands)
- [15) Development Workflow](#15-development-workflow)
- [16) Debugging, Troubleshooting, and Common Errors](#16-debugging-troubleshooting-and-common-errors)
- [17) Startup Sequence and Runtime Behavior (Detailed)](#17-startup-sequence-and-runtime-behavior-detailed)
- [18) Assumptions and Inferred Behavior](#18-assumptions-and-inferred-behavior)

---

## 1) Project Overview

This project is an internal employee assistant platform with:
- **Authentication + RBAC** (employee, manager, HR, IT, admin)
- **HR workflows** (policy Q&A, leave application, approvals, balances)
- **IT workflows** (ticket creation/update, outage awareness, asset request approvals)
- **Conversational orchestration** using **LangGraph**
- **RAG** over handbook documents using **ChromaDB**
- **Email notifications** via a Power Automate webhook
- **Admin analytics + audit logs**

Core stack:
- FastAPI
- SQLAlchemy + SQLite
- LangChain/LangGraph
- ChromaDB + sentence-transformer embeddings
- Gemini (primary) + Groq (fallback/fast classifier)

---

## 2) Architecture and Runtime Flow

### Entry and boot
1. `app/main.py` creates the FastAPI app.
2. On startup, it initializes DB tables (`init_db()`), checks API key readiness, and configures optional LangSmith tracing.
3. Routers are mounted under:
   - `/auth`
   - `/hr`
   - `/it`
   - `/chat`
   - `/admin`

### Request lifecycle
1. HTTP request enters FastAPI.
2. `log_request` middleware logs timing and writes an audit log entry (best effort).
3. Auth-protected routes resolve user via JWT (`get_current_user`).
4. RBAC checks run via dependency guards and in-endpoint logic.
5. Endpoint executes domain logic:
   - Direct tools (`leave_tools`, `ticket_tools`) for transactional operations
   - RAG chain for policy Q&A
   - LangGraph pipeline for `/chat`
6. Response returns and middleware writes final status to `audit_logs`.

### LangGraph flow (`/chat`)
1. `router_node` classifies intent (`router_agent.classify_intent`).
2. Graph routes to one node:
   - `hr_rag`
   - `hr_leave`
   - `it_support`
   - `admin_analytics`
   - `general`
3. Node returns structured output: response, optional sources, confidence.
4. Graph checkpoint memory is persisted in `db/graph_memory.db`.

---

## 3) Setup On a Different PC

### Recommended Python Version

Use **Python 3.12.10** (office standard).

Note: On some Windows machines, `chroma-hnswlib` may need local compilation. If that happens, install Microsoft C++ Build Tools (MSVC v14+ and Windows SDK) and retry.

---

### A) First-time setup (Windows, PowerShell, Python 3.12.10)

```powershell
# 1) Clone
git clone <your-repo-url>
cd OpenSourceAssignment2

# 2) Create + activate virtual environment with Python 3.12.10
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3) Upgrade pip tooling
python -m pip install --upgrade pip setuptools wheel

# 4) Install dependencies
pip install -r requirements.txt
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

---

### B) Environment variables

Create `.env` in repo root and configure (at minimum):

```env
DATABASE_URL=sqlite:///./db/copilot.db
JWT_SECRET_KEY=change_me
JWT_ALGORITHM=HS256
JWT_EXP_MINUTES=1440

GOOGLE_API_KEY=...
GROQ_API_KEY=...

POWER_AUTOMATE_WEBHOOK_URL=...

# Optional tracing
LANGSMITH_TRACING=false
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=employee-copilot
```

---

### C) Initialize data + vector store

```powershell
# Ensure venv is active first
python -m app.seed
python -m app.rag.ingest
```

---

### D) Run services

```powershell
# API server
uvicorn app.main:app --reload
```

Optional MCP server in another terminal:

```powershell
python -m app.mcp_server
```

Optional static frontend preview:

```powershell
python -m http.server 5500 --directory frontend
```

---

### E) Useful day-to-day commands

```powershell
# Rebuild embeddings after handbook updates
python -m app.rag.ingest

# Reseed sample data
python -m app.seed

# Run tests
pytest tests/
```

---

### F) If installation fails on Python 3.12.10 (Windows)

Install **Microsoft C++ Build Tools** (MSVC v14+ and Windows SDK), then:

```powershell
pip install -r requirements.txt
```

If the error mentions `chroma-hnswlib` and `Microsoft Visual C++ 14.0 or greater is required`, this step resolves it.

---

## 4) API Surface Summary

- `GET /` root metadata
- `GET /health` app health
- `POST /auth/login`, `GET /auth/me`
- `POST /hr/policy/ask`, `POST /hr/chat`
- `POST /hr/leave/apply`, `GET /hr/leave/balance`, `GET /hr/leave/my-requests`
- `GET /hr/leave/pending-approvals`, `POST /hr/leave/approve`, `POST /hr/leave/cancel`
- `POST /it/tickets/create`, `GET /it/tickets/my`, `GET /it/tickets/all`, `PUT /it/tickets/update`
- `POST /it/assets/request`, `GET /it/assets/my`, `POST /it/assets/approve`
- `POST /chat`, `DELETE /chat/memory`
- `GET /admin/stats/overview`, `GET /admin/stats/leaves`, `GET /admin/stats/tickets`, `GET /admin/audit-logs`

---

## 5) Full Python File Documentation

### Python Module Index

| File | Primary responsibility |
|---|---|
| [`app/main.py`](#file-app-main-py) | FastAPI app assembly, startup initialization, route registration |
| [`app/config.py`](#file-app-config-py) | Environment settings model and runtime config helpers |
| [`app/database.py`](#file-app-database-py) | SQLAlchemy engine/session wiring and DB lifecycle dependency |
| [`app/models.py`](#file-app-models-py) | ORM entities and enums for users, leave, IT, audit data |
| [`app/middleware/auth.py`](#file-app-middleware-auth-py) | Password hashing/verification and JWT current-user dependency |
| [`app/middleware/rbac.py`](#file-app-middleware-rbac-py) | Reusable role-based authorization guards |
| [`app/middleware/logging_mw.py`](#file-app-middleware-logging-mw-py) | Request timing and DB-backed audit logging |
| [`app/schemas/auth.py`](#file-app-schemas-auth-py) | Auth-related Pydantic request/response models |
| [`app/schemas/hr.py`](#file-app-schemas-hr-py) | HR-related request/response payload schemas |
| [`app/schemas/it.py`](#file-app-schemas-it-py) | IT-related request payload schemas |
| [`app/routers/auth.py`](#file-app-routers-auth-py) | Login and authenticated profile endpoints |
| [`app/routers/hr.py`](#file-app-routers-hr-py) | HR policy, leave, and approval endpoints |
| [`app/routers/it.py`](#file-app-routers-it-py) | IT tickets, asset request, and approval endpoints |
| [`app/routers/chat.py`](#file-app-routers-chat-py) | Unified chat endpoint powered by LangGraph |
| [`app/routers/admin.py`](#file-app-routers-admin-py) | Admin analytics and audit log endpoints |
| [`app/tools/leave_tools.py`](#file-app-tools-leave-tools-py) | Core leave business rules and DB operations |
| [`app/tools/ticket_tools.py`](#file-app-tools-ticket-tools-py) | Ticket/outage/asset inventory business logic |
| [`app/rag/retriever.py`](#file-app-rag-retriever-py) | Chroma retrieval layer and embedding-backed search |
| [`app/rag/ingest.py`](#file-app-rag-ingest-py) | PDF extraction, chunking, and vector ingestion pipeline |
| [`app/agents/llm_factory.py`](#file-app-agents-llm-factory-py) | LLM provider/model creation and fallback composition |
| [`app/agents/router_agent.py`](#file-app-agents-router-agent-py) | Intent classification chain with keyword fallback |
| [`app/agents/rag_agent.py`](#file-app-agents-rag-agent-py) | RAG answer generation for HR policy Q&A |
| [`app/agents/email_agent.py`](#file-app-agents-email-agent-py) | Email payload creation and webhook dispatch |
| [`app/agents/graph.py`](#file-app-agents-graph-py) | Multi-node LangGraph orchestration and conversation state |
| [`app/mcp_server.py`](#file-app-mcp-server-py) | FastMCP tool server exposing HR/IT operations |
| [`app/seed.py`](#file-app-seed-py) | Initial sample data bootstrapping script |
| [`docs/graph_png.py`](#file-docs-graph-png-py) | Architecture image generation script (legacy variant) |
| [`docs/generate_langgraph_structure_png.py`](#file-docs-generate-langgraph-structure-png-py) | Updated architecture image generation script |

<a id="file-app-main-py"></a>
## `app/main.py`

**Role:** Application composition and startup orchestration.

**Functions**
- `startup()`
  - Initializes all DB tables.
  - Verifies that at least one LLM provider key exists.
  - Configures LangSmith env vars when enabled.
  - Prints startup diagnostics.
- `health()`
  - Returns a health payload for uptime monitoring.
- `root()`
  - Returns app metadata and docs links.

**Key behavior**
- Mounts static frontend at `/app`.
- Adds CORS middleware (currently permissive).
- Registers all API routers.

---

<a id="file-app-config-py"></a>
## `app/config.py`

**Role:** Centralized environment-backed configuration.

**Primary class**
- `Settings`
  - Holds DB, JWT, LLM keys, webhook URL, tracing flags, and app metadata.

**Functions**
- `get_settings()`
  - Cached singleton accessor.
- `configure_langsmith()`
  - Populates process env vars for tracing if enabled.

---

<a id="file-app-database-py"></a>
## `app/database.py`

**Role:** SQLAlchemy bootstrap and dependency wiring.

**Functions**
- `init_db()`
  - Creates all tables from ORM metadata.
- `get_db()`
  - Request-scoped DB session provider (`yield` pattern).

**Side effects**
- Ensures local `db/` path exists.

---

<a id="file-app-models-py"></a>
## `app/models.py`

**Role:** Domain schema and relationship model.

**Enums**
- `RoleEnum`, `LeaveStatusEnum`, `LeaveTypeEnum`, `TicketStatusEnum`, `TicketPriorityEnum`, `AssetStatusEnum`

**Models**
- `User`: identity, credentials, role, manager relations.
- `LeaveBalance`: annual leave buckets per employee/type/year.
- `HolidayCalendar`: non-working days used by leave calculations.
- `LeaveRequest`: leave transactions and approval metadata.
- `ITTicket`: issue lifecycle tracking.
- `KnownOutage`: active outage declarations for triage behavior.
- `AssetRequest`: two-stage approval workflow (manager -> IT).
- `AuditLog`: request-level audit and telemetry.

---

<a id="file-app-middleware-auth-py"></a>
## `app/middleware/auth.py`

**Role:** Password + JWT auth utilities and authenticated-user dependency.

**Functions**
- `verify_password(plain_password, hashed_password)` -> `bool`
- `hash_password(password)` -> `str`
- `create_access_token(data)` -> JWT string
- `get_current_user(token, db)` -> `User`
  - Decodes JWT, validates subject, loads active user, raises 401/403 style errors when invalid.

---

<a id="file-app-middleware-rbac-py"></a>
## `app/middleware/rbac.py`

**Role:** Reusable role guard dependencies.

**Functions**
- `require_roles(allowed_roles)`
  - Factory returning a dependency closure that enforces allowed roles.
- `require_manager_or_above(current_user)`
  - Explicit guard for manager/HR/admin style access.

**Prebuilt guards**
- `require_hr_or_admin`
- `require_it_or_admin`
- `require_admin_only`

---

<a id="file-app-middleware-logging-mw-py"></a>
## `app/middleware/logging_mw.py`

**Role:** Request tracing + audit persistence.

**Functions**
- `log_request(request, call_next)`
  - Wraps request processing, measures duration, captures status code.
- `_write_audit_log(request, status_code, duration_ms)`
  - Persists audit row with endpoint/method/user/time/tool hints.

**Notes**
- Token parsing is best-effort.
- Logging is intentionally non-fatal to request lifecycle.

---

<a id="file-app-schemas-auth-py"></a>
## `app/schemas/auth.py`

**Role:** Auth DTO definitions.

**Models**
- `Token`
- `TokenData`
- `UserOut`
- `LoginRequest`

---

<a id="file-app-schemas-hr-py"></a>
## `app/schemas/hr.py`

**Role:** HR request/response contracts.

**Models**
- `PolicyQuestionRequest`
- `PolicyQuestionResponse`
- `LeaveApplyRequest`
- `LeaveApprovalRequest`
- `ChatRequest`

---

<a id="file-app-schemas-it-py"></a>
## `app/schemas/it.py`

**Role:** IT endpoint payload contracts.

**Models**
- `TicketCreateRequest`
- `TicketUpdateRequest`
- `AssetRequestCreate`

---

<a id="file-app-routers-auth-py"></a>
## `app/routers/auth.py`

**Role:** Login and identity endpoints.

**Functions / Endpoints**
- `login(payload, db)` -> `POST /auth/login`
  - Validates employee ID + password, generates bearer token.
- `get_me(current_user)` -> `GET /auth/me`
  - Returns authenticated user profile.

---

<a id="file-app-routers-hr-py"></a>
## `app/routers/hr.py`

**Role:** HR domain API surface.

**Functions / Endpoints**
- `ask_policy(...)` -> `POST /hr/policy/ask`
  - Calls RAG agent for policy question answering.
- `hr_chat(...)` -> `POST /hr/chat`
  - Lightweight intent route for HR-focused chat interactions.
- `apply_leave_endpoint(...)` -> `POST /hr/leave/apply`
  - Validates and stores pending leave request.
  - Sends approval email to manager/approver flow.
- `leave_balance(...)` -> `GET /hr/leave/balance`
- `my_leave_requests(...)` -> `GET /hr/leave/my-requests`
- `pending_approvals(...)` -> `GET /hr/leave/pending-approvals`
  - Scope depends on role and org hierarchy.
- `approve_leave_endpoint(...)` -> `POST /hr/leave/approve`
  - Approve/reject, updates balance on approval, sends notification.
- `cancel_leave(...)` -> `POST /hr/leave/cancel`
  - Allows cancellation of own pending requests.

---

<a id="file-app-routers-it-py"></a>
## `app/routers/it.py`

**Role:** IT support + asset lifecycle API.

**Functions / Endpoints**
- `create_ticket_endpoint(...)` -> `POST /it/tickets/create`
  - Handles outage-aware response, dedupe checks, ticket creation, email response.
- `my_tickets(...)` -> `GET /it/tickets/my`
- `all_tickets(...)` -> `GET /it/tickets/all` (IT/Admin)
- `update_ticket(...)` -> `PUT /it/tickets/update` (IT/Admin)
  - Status assignment/resolution updates with optional requester notification.
- `request_asset(...)` -> `POST /it/assets/request`
  - Creates manager-approval-pending request and emails manager.
- `my_asset_requests(...)` -> `GET /it/assets/my`
- `approve_asset(...)` -> `POST /it/assets/approve`
  - Manager stage then IT stage; can reject at either stage.

---

<a id="file-app-routers-chat-py"></a>
## `app/routers/chat.py`

**Role:** Unified assistant endpoint over LangGraph.

**Functions / Endpoints**
- `chat(request, current_user, db)` -> `POST /chat`
  - Passes message + identity context into graph.
  - Returns intent, response, sources, confidence.
  - Maps config/runtime exceptions to user-safe HTTP errors.
- `clear_memory(current_user)` -> `DELETE /chat/memory`
  - Acknowledges memory clear action.

---

<a id="file-app-routers-admin-py"></a>
## `app/routers/admin.py`

**Role:** Operational analytics and logs for privileged roles.

**Functions / Endpoints**
- `overview(...)` -> `GET /admin/stats/overview`
  - System-level totals (users, tickets, leaves, pending items).
- `leave_stats(...)` -> `GET /admin/stats/leaves`
  - Leave distribution by type/status/department and usage totals.
- `ticket_stats(...)` -> `GET /admin/stats/tickets`
  - Ticket metrics by status/priority/type and mean resolution timing.
- `audit_logs(...)` -> `GET /admin/audit-logs`
  - Recent log records with optional endpoint filtering.

---

<a id="file-app-tools-leave-tools-py"></a>
## `app/tools/leave_tools.py`

**Role:** Authoritative leave business logic.

**Functions**
- `generate_leave_id()`
  - Generates unique leave request identifier.
- `get_working_days(start_date, end_date, db)`
  - Counts days excluding weekends and holiday table entries.
- `check_overlapping_leave(employee_id, start_date, end_date, db)`
  - Prevents duplicate period bookings.
- `apply_leave(employee_id, leave_type, start_date, end_date, reason, db)`
  - Core creation path:
    - date validation
    - overlap check
    - leave balance check
    - pending request insert
- `get_leave_balance(employee_id, year, db)`
  - Returns structured balances (used/available/total per leave type).
- `approve_leave(request_id, approver_id, action, notes, db)`
  - Handles approval/rejection + ledger updates.
- `get_my_leave_requests(employee_id, db)`
  - Own leave history and status view.
- `get_company_leave_stats(db)`
  - Aggregate HR analytics.
- `get_pending_approvals(approver_id, approver_role, db)`
  - Visibility-scoped queue of pending leave requests.

---

<a id="file-app-tools-ticket-tools-py"></a>
## `app/tools/ticket_tools.py`

**Role:** Ticketing and IT inventory helper logic.

**Functions**
- `generate_ticket_id()`
- `check_known_outage(issue_type, db)`
  - Detects matching active outages.
- `check_duplicate_ticket(requester_id, issue_type, db)`
  - Detects open/in-progress duplicate requests.
- `create_ticket(requester_id, issue_type, description, db)`
  - Applies outage + duplicate gating, computes defaults, inserts ticket.
- `get_all_open_tickets(db)`
- `get_my_tickets(requester_id, db)`
- `get_inventory_status(db)`
  - Summarizes asset request states and pending approvals.

---

<a id="file-app-rag-retriever-py"></a>
## `app/rag/retriever.py`

**Role:** Vector retrieval abstraction on Chroma.

**Functions**
- `_get_collection()`
  - Initializes persistent Chroma collection singleton and embedding function.
- `retrieve(query, top_k=5, department_filter=None)`
  - Returns ranked chunks with source metadata and relevance score.

---

<a id="file-app-rag-ingest-py"></a>
## `app/rag/ingest.py`

**Role:** Document ingestion and vectorization pipeline.

**Functions**
- `extract_text_from_pdf(pdf_path)`
  - Pulls text and table-like content from each page.
- `chunk_text(text, chunk_size, overlap)`
  - Sliding-window chunk split with overlap.
- `ingest()`
  - Recreates/refreshes collection and writes chunk embeddings.

**Run**
- `python -m app.rag.ingest`

---

<a id="file-app-agents-llm-factory-py"></a>
## `app/agents/llm_factory.py`

**Role:** Provider/model selection and fallback configuration.

**Functions**
- `get_primary_llm(...)` (Gemini)
  - Returns the main/default model used for higher-quality response generation in core assistant flows.
- `get_fast_llm(...)` (Groq fast)
  - Returns a low-latency model intended for speed-sensitive tasks (for example, intent routing/classification style operations).
- `get_fallback_llm(...)` (Groq larger fallback)
  - Returns a backup model used when the primary model is unavailable/errors, improving runtime resilience.
- `get_llm_with_fallback(...)`
  - Composes the primary model with fallback behavior so calls can fail over automatically instead of hard-failing immediately.

---

<a id="file-app-agents-router-agent-py"></a>
## `app/agents/router_agent.py`

**Role:** Intent router classifier.

**Functions**
- `_get_current_time_ist()`
- `_get_classifier_chain()`
- `_keyword_fallback(message)`
  - Deterministic fallback when LLM classify fails.
- `classify_intent(user_message)`
  - LLM classification + schema parsing + confidence normalization.

---

<a id="file-app-agents-rag-agent-py"></a>
## `app/agents/rag_agent.py`

**Role:** HR policy QA pipeline.

**Functions**
- `_get_rag_chain()`
  - Lazy chain construction.
- `answer_policy_question(question, user_role="employee")`
  - Retrieves context chunks and generates grounded answer with citations.

---

<a id="file-app-agents-email-agent-py"></a>
## `app/agents/email_agent.py`

**Role:** Notification dispatch abstraction.

**Functions**
- `send_email(to, subject, body, email_type="general")`
  - Async webhook dispatch to Power Automate.
- `build_leave_approval_email(...)`
  - Constructs manager approval email payload text.
- `send_email_sync(...)`
  - Synchronous wrapper for non-async contexts.

---

<a id="file-app-agents-graph-py"></a>
## `app/agents/graph.py`

**Role:** Main orchestration brain using LangGraph.

**Core data shape**
- `AgentState`: message history + user context + intent + response + sources + confidence.

**Node/function responsibilities**
- `router_node(state)`
  - Sets `state.intent` via classifier.
- `hr_rag_node(state)`
  - Policy answer path, with follow-up context assistance.
- `_run_leave_form(...)`
  - Collects missing leave fields, validates, submits leave, notifies approver.
- `_run_ticket_form(...)`
  - Collects issue details, creates ticket, notifies requester.
- `_run_asset_form(...)`
  - Collects asset request details, creates request, notifies manager.
- `hr_leave_node(state)`
  - Handles leave actions: apply, balance, history, pending approvals, approve actions, summary stats.
- `it_support_node(state)`
  - Handles ticket actions, updates, listing, and asset workflows with role checks.
- `admin_analytics_node(state)`
  - Handles admin stats and audit requests.
- `general_node(state)`
  - Non-domain fallback conversation.
- `_route(state)`
  - Intent -> node mapping.
- `_build_graph()`
  - Graph assembly + checkpoint config.
- `get_graph()`
  - Singleton compiled graph.
- `invoke_graph(...)`
  - Public runtime entry used by `/chat`.

**Persistence**
- Uses SQLite checkpointer (`db/graph_memory.db`) with thread id keyed to employee id.

---

<a id="file-app-mcp-server-py"></a>
## `app/mcp_server.py`

**Role:** Exposes HR/IT operations through FastMCP.

**MCP tool functions**
- `apply_leave`
- `get_leave_balance`
- `get_leave_requests`
- `approve_leave_request`
- `answer_hr_policy`
- `get_pending_approvals`
- `create_it_ticket`
- `get_ticket_status`
- `get_all_tickets`
- `update_ticket_status`
- `request_asset`
- `approve_asset_request`
- `get_asset_requests`
- `inventory_status`

**Other**
- `health_check` route
- Module entrypoint runs MCP server on port `8001`.

---

<a id="file-app-seed-py"></a>
## `app/seed.py`

**Role:** Seeds foundational org data.

**Function**
- `seed()`
  - Creates sample users with roles/manager links.
  - Initializes leave balances.
  - Inserts holiday calendar entries.

**Run**
- `python -m app.seed`

---

<a id="file-docs-graph-png-py"></a>
## `docs/graph_png.py`

**Role:** Generates architecture image of graph flow.

**Function**
- `create_graph_png()`
  - Draws nodes/edges/legend and writes `docs/langgraph_structure.png`.

---

<a id="file-docs-generate-langgraph-structure-png-py"></a>
## `docs/generate_langgraph_structure_png.py`

**Role:** Updated/alternative architecture image generator.

**Functions**
- `_load_font(size)`
- `main()`
  - Draws and saves `docs/langgraph_structure_updated.png`.

---

## 6) Data and State Locations

- App database: `db/copilot.db`
- LangGraph memory DB: `db/graph_memory.db`
- Chroma persistence path: under `app/rag/chroma_db` (created during ingest)
- Static frontend: `frontend/`

---

## 7) Security and Access Model

- JWT token contains employee identity.
- Route-level dependencies enforce role checks.
- Some endpoints add explicit in-function role/hierarchy checks for stricter control.
- Audit logging captures endpoint usage with response code and timing.

---

## 8) Deployment Notes

- For production:
  - lock CORS to trusted origins
  - rotate JWT secret and reduce token lifetime as needed
  - avoid plaintext-like sample credentials from seed data
  - configure stable persistent storage path for both SQLite and Chroma
  - run behind a process manager/reverse proxy

---

## 9) Quick Start (Minimal)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.seed
python -m app.rag.ingest
uvicorn app.main:app --reload
```

---

## 10) Features and Capabilities

| Area | Capability | Notes |
|---|---|---|
| Authentication | JWT-based login/session | `POST /auth/login`, bearer token dependency |
| Authorization | Role-based access control | employee/manager/hr/it/admin checks |
| HR | Leave lifecycle automation | apply, approve/reject, cancel, balances, pending approvals |
| HR AI | Policy Q&A with retrieval | handbook chunks + LLM answer with sources |
| IT | Ticketing workflow | create, dedupe, outage-aware behavior, update status |
| IT Assets | Multi-step approvals | manager stage then IT stage |
| Conversation | Unified agent endpoint | intent router + domain nodes via LangGraph |
| Observability | Request audit logs | latency/status/user/tool hints stored in DB |
| Integrations | Email notifications | Power Automate webhook |
| Extensibility | MCP tool server | HR/IT operations exposed as MCP tools |

---

## 11) Technology Choices and Rationale

| Technology | Why it is used in this project |
|---|---|
| FastAPI | High-performance async API framework with automatic OpenAPI docs (`/docs`) and clean dependency injection for auth/DB/session handling. |
| SQLAlchemy | Robust ORM and relational modeling for transactional workflows (leave, ticketing, approvals, audit logs) with clear model relationships. |
| SQLite | Lightweight local database, easy to bootstrap in dev/office environments without separate DB server setup. |
| Pydantic | Strict request/response validation and typed schemas to keep API contracts explicit and safer. |
| JWT (`python-jose`) | Stateless authentication tokens suitable for API-first services and role-based authorization checks. |
| Passlib/Bcrypt | Secure password hashing and verification for user login credentials. |
| LangGraph | Stateful multi-agent orchestration for route-by-intent conversational workflows and multi-step form handling. |
| LangChain | Prompt, chain, and model abstraction layer used by router and RAG agents. |
| ChromaDB | Persistent local vector store used for handbook retrieval and source-grounded policy responses. |
| Sentence Transformers / Tokenizers | Embedding and text processing backbone for semantic retrieval quality. |
| Gemini + Groq | Dual-provider strategy: Gemini as strong primary reasoning model, Groq models for fast routing and fallback resilience. |
| FastMCP | Optional MCP tool surface to expose HR/IT operations for external MCP-compatible clients. |
| Uvicorn | ASGI server for running FastAPI with reload support in development. |
| httpx | Async HTTP client used for webhook-based email integration and external API calls. |

Design intent summary:
- Keep core business logic deterministic in `tools/` and routers.
- Use AI where it adds value (intent routing, natural-language policy responses, chat orchestration), not for core accounting rules.
- Preserve local-first operability (SQLite + local Chroma) for easier setup across office/dev machines.

### Alternatives Considered

| Current choice | Common alternative(s) | Why current choice fits this project |
|---|---|---|
| FastAPI | Django, Flask | FastAPI gives async support, automatic OpenAPI docs, and strong typing with minimal boilerplate for API-first architecture. |
| SQLAlchemy + SQLite | Django ORM + Postgres, raw SQL | SQLAlchemy allows explicit relational modeling while SQLite keeps local setup friction low for office/dev onboarding. |
| JWT auth | Server sessions + cookies, OAuth-only | JWT fits stateless API consumption across routes and services without centralized session store requirements. |
| LangGraph | Single prompt chain, custom state machine | LangGraph gives explicit node/edge flow, durable memory, and cleaner multi-intent conversational orchestration. |
| ChromaDB local persistence | Pinecone/Weaviate/FAISS-only | Chroma offers straightforward local persistent vector storage, matching the project's local-first deployment style. |
| Gemini + Groq mix | Single-model provider only | Multi-provider setup improves resilience (fallback paths) and allows fast/cheap routing with stronger primary reasoning model. |
| FastMCP optional server | Only REST endpoints | MCP layer enables future tool interoperability with MCP clients while keeping existing REST API intact. |
| Power Automate webhook email | SMTP directly, SendGrid API | Power Automate aligns with typical enterprise workflows and no custom SMTP server management. |

Tradeoff note:
- A production-scale cloud deployment may eventually prefer managed Postgres + managed vector DB + centralized observability stack, but current choices optimize for portability, rapid setup, and predictable local execution.

---

## 12) Expected Directory Structure

```text
OpenSourceAssignment2/
├── app/
│   ├── agents/                 # LLM router, RAG answering, graph orchestration, email
│   ├── middleware/             # auth, RBAC, request logging
│   ├── rag/                    # PDF ingestion + Chroma retrieval
│   ├── routers/                # FastAPI endpoints by domain
│   ├── schemas/                # Pydantic request/response models
│   ├── tools/                  # domain business logic (leave, ticket)
│   ├── config.py               # environment-backed settings
│   ├── database.py             # SQLAlchemy engine/session
│   ├── main.py                 # FastAPI app entrypoint
│   ├── mcp_server.py           # FastMCP server entrypoint
│   ├── models.py               # SQLAlchemy ORM models
│   └── seed.py                 # sample data initializer
├── db/                         # SQLite DB files created at runtime
├── docs/                       # architecture image generators
├── frontend/                   # static frontend assets
├── requirements.txt            # pinned dependencies
└── README.md
```

---

## 13) Prerequisites (Different PC)

| Requirement | Windows | macOS | Linux |
|---|---|---|---|
| Python | 3.12.10 | 3.12.x | 3.12.x |
| pip | Latest recommended | Latest recommended | Latest recommended |
| Git | Required | Required | Required |
| Build toolchain (only if needed) | MSVC Build Tools v14+ | Xcode CLT | `build-essential`, `python3-dev` |

If `chroma-hnswlib` attempts a source build, install platform build tools and retry.

---

## 14) Cross-Platform Setup Commands

### Windows (PowerShell)

```powershell
git clone <your-repo-url>
cd OpenSourceAssignment2
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
python -m app.seed
python -m app.rag.ingest
uvicorn app.main:app --reload
```

### macOS/Linux (bash/zsh)

```bash
git clone <your-repo-url>
cd OpenSourceAssignment2
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
python -m app.seed
python -m app.rag.ingest
uvicorn app.main:app --reload
```

---

## 15) Development Workflow

1. Create and activate virtual environment.
2. Install dependencies from `requirements.txt`.
3. Add/adjust `.env` keys.
4. Run seed and ingest scripts if DB/vector store must be refreshed.
5. Start API server (`uvicorn app.main:app --reload`).
6. Use `/docs` OpenAPI UI for endpoint testing.
7. Run tests when available (`pytest tests/`).
8. Re-ingest handbook whenever source policy docs are updated.

Recommended terminal split:
- Terminal A: API server
- Terminal B: MCP server (optional)
- Terminal C: frontend static server (optional)

---

## 16) Debugging, Troubleshooting, and Common Errors

### 15.1 Dependency/installation issues

| Symptom | Likely cause | Fix |
|---|---|---|
| `Failed building wheel for chroma-hnswlib` | Native extension build required | Install platform C/C++ build tools, rerun `pip install -r requirements.txt` |
| `Invalid requirement: a\x00i\x00o...` | Corrupted `requirements.txt` encoding | Re-save file as UTF-8 (no null bytes) |
| `tokenizers` conflict with `chromadb` | Incompatible tokenizers/transformers pair | Keep `tokenizers==0.20.3` and compatible transformers pin |

### 15.2 Runtime/auth issues

| Symptom | Likely cause | Fix |
|---|---|---|
| `401 Unauthorized` on protected routes | Missing/expired JWT | Login again via `/auth/login`, pass `Authorization: Bearer <token>` |
| `403 Forbidden` | Role mismatch | Use user with required role (IT/HR/Admin/Manager as needed) |
| Empty/weak RAG answers | Ingestion not run or outdated | Run `python -m app.rag.ingest` after updating docs |
| No emails sent | Missing webhook env var | Set `POWER_AUTOMATE_WEBHOOK_URL` in `.env` |

### 15.3 Logging and diagnostics

- HTTP request auditing is written to `audit_logs` table.
- For startup issues, check console logs from `uvicorn`.
- For LLM routing/agent issues, verify `GOOGLE_API_KEY` and `GROQ_API_KEY`.
- Optionally enable LangSmith tracing in `.env`.

---

## 17) Startup Sequence and Runtime Behavior (Detailed)

1. **Process start**: `uvicorn app.main:app --reload`.
2. **Import-time initialization**:
   - settings loaded from `.env`
   - DB engine/session ready
   - routers and middleware registered
3. **FastAPI startup event**:
   - `init_db()` creates tables
   - configuration checks print readiness
4. **Request handling**:
   - middleware logs start time and captures endpoint metadata
   - auth dependency decodes JWT (if route protected)
   - endpoint executes business logic or graph orchestration
   - middleware writes `AuditLog` row and response timing
5. **Background external behaviors**:
   - email webhook calls for leave/ticket/asset events
   - vector search calls to local Chroma store
   - LLM calls to Gemini/Groq providers
6. **State persistence**:
   - domain data in `db/copilot.db`
   - conversation checkpoints in `db/graph_memory.db`

---

## 18) Assumptions and Inferred Behavior

The following are informed inferences from code patterns:
- `DELETE /chat/memory` currently returns success confirmation and may not fully purge persisted LangGraph checkpoints.
- In `app/mcp_server.py`, tool function names shadow imported tool names (`apply_leave`, `get_leave_balance`) and may require refactoring for reliability.
- Seed data appears intended for local/dev bootstrapping rather than production identity provisioning.


