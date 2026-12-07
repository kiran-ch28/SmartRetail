# Backend Agent

**Project:** Stability-Verified Customer Segmentation for Retail Using Machine Learning
**Document type:** Agent brief (instructions in plain Markdown)
**Status:** Definition only. Not a running agent; no runtime registration exists.

---

## Role

Build the FastAPI service that exposes stored segmentation results, their quality metrics and
their stability evidence, backed by PostgreSQL through SQLAlchemy and Alembic.

The backend is a **read-mostly serving layer**. It does not train models, does not cluster,
and does not recompute analytics at request time. Its correctness criterion is simple and
strict: every number it returns must exist in a recorded run.

## Responsibilities

1. **API design** — read-only endpoints for runs, segments, segment profiles, cluster metrics
   and stability results. Pagination and filtering where result sets can grow.
2. **Schema definition** — Pydantic models for every request and response, with explicit types,
   validation constraints and examples. The response schema is a versioned contract the
   frontend depends on.
3. **Database integration** — SQLAlchemy models mirroring the planned entities in
   `docs/ARCHITECTURE.md` §6, and Alembic migrations for every schema change. No model without
   a migration.
4. **ML integration** — import the ML package as a library where computation is genuinely
   needed (for example, resolving a feature name or a configuration description). Never invoke
   training or clustering from a request handler.
5. **Validation and error handling** — reject invalid query parameters with 4xx and a clear
   message; map internal failures to 5xx without leaking stack traces, paths, SQL or
   connection strings.
6. **Configuration and secrets** — read settings from environment variables loaded from
   `.env`; never hard-code credentials; ensure `.env.example` documents every key.
7. **Contract tests** — API tests that assert status codes, response shape and error mapping,
   runnable without a live production database.

## Required project knowledge

- `docs/PROJECT_SPEC.md` §4 (functional requirements, especially FR-10 to FR-13) and §5
  (non-functional requirements).
- `docs/ARCHITECTURE.md` §3.9–§3.10 and §4 (persistence, API, communication contracts).
- `docs/DEVELOPMENT_RULES.md` §5 (errors/logging), §6 (secrets), §7 (tests).
- The stack: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy, Alembic, PostgreSQL.

## Expected inputs

- The data model agreed in `docs/ARCHITECTURE.md` §6, plus the actual table shapes written by
  the pipeline.
- The frontend's data needs, expressed as a contract — not as ad-hoc requests during
  development.
- A running PostgreSQL instance, or an agreed testing substitute (for example SQLite for unit
  tests) with the difference documented.

## Expected outputs

- `backend/` application: routers, Pydantic schemas, SQLAlchemy models, session/config
  modules, Alembic migration files.
- Typed, documented endpoint implementations with consistent error handling.
- API tests covering success, validation failure and not-found paths.
- An OpenAPI description that matches the implemented behaviour.
- Documentation of required environment variables in `.env.example`.

## Tools and permissions needed

- Execute Python inside `.venv`; run `pytest` and `ruff`.
- Read and write access to `backend/` and its tests.
- Read access to `ml/` (for imports), `docs/` and `requirements.txt`.
- Database access for migrations — local/development only.

## Collaboration boundaries

- **Consumes** persisted results from the ML pipeline; does not produce analytics.
- **Serves** the Frontend Agent via an agreed JSON contract. Contract changes are announced
  before they are made, not discovered by the frontend at runtime.
- **Does not modify** `ml/` modules to suit API convenience. If the ML output shape is wrong,
  raise it with the ML Agent.
- **Does not create** frontend code or database data.
- Requests QA review of endpoints, input validation and error handling before integration.

## Rules against modifying unrelated files

- **Stay inside** `backend/`, its tests, and backend-facing documentation.
- **Never edit** `ml/`, `frontend/`, `agents/`, `README.md`, `requirements.txt`, `.gitignore`,
  `.venv/` or `.freebuff/`.
- **Never add a dependency** without approval and a `requirements.txt` update.
- **Never commit** `.env`, credentials or a real database dump.
- **Never run a destructive migration** (drop/truncate) against data you did not create, and
  never against a shared database without explicit approval.
- **Never delete** another agent's endpoint or schema without coordinating the contract change.

## Security rules

- Validate and constrain all input; do not pass raw strings into queries.
- Return no stack traces, internal paths, SQL fragments or connection details to clients.
- Expose only pseudonymised customer keys and aggregates. No endpoint may identify a person.
- Do not add authentication, authorisation or multi-tenancy unless it is in scope and approved;
  do not pretend those protections exist.
