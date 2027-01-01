# fastapi-starter

[![CI](https://github.com/SmBarot101/fastapi-starter/actions/workflows/ci.yml/badge.svg)](https://github.com/SmBarot101/fastapi-starter/actions/workflows/ci.yml)

A small FastAPI project that shows how to structure a real API. It has one
resource, items, and keeps HTTP code, business rules and storage in separate
layers. It also covers the parts that most projects need early: typed settings,
one error format, request IDs, logging, tests and CI. It is meant for developers
who know Python and want to see how the pieces of a FastAPI project fit together.

## Quick start

You need Python 3.12 or newer. Check with `python3 --version`.

macOS and Linux:

```bash
git clone https://github.com/SmBarot101/fastapi-starter.git
cd fastapi-starter
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:create_app --factory --reload
```

Windows (PowerShell):

```powershell
git clone https://github.com/SmBarot101/fastapi-starter.git
cd fastapi-starter
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:create_app --factory --reload
```

Open <http://127.0.0.1:8000/docs> to try the API in your browser. Press Ctrl+C to
stop the server.

On macOS and Linux, the Makefile has short names for common tasks:

| Command          | What it does                                        |
| ---------------- | --------------------------------------------------- |
| `make install`   | Create `.venv` and install all packages             |
| `make dev`       | Run the server and restart it when code changes     |
| `make test`      | Run the tests, and fail if coverage is below 90%    |
| `make lint`      | Check code style and formatting                     |
| `make format`    | Fix code style and formatting                       |
| `make typecheck` | Check types with mypy                               |
| `make check`     | Run lint, typecheck and test                        |

On Windows, activate `.venv` and run the tools directly: `pytest`,
`ruff check .`, `ruff format .` and `mypy`.

To run the app in Docker instead:

```bash
docker build --tag fastapi-starter .
docker run --rm --publish 8000:8000 fastapi-starter
```

## Project structure

```text
app/
  __init__.py                      the app version
  main.py                          create_app(), which connects all the parts
  core/config.py                   typed settings from environment variables
  core/logging.py                  logging setup
  core/errors.py                   app exceptions and the error handlers
  core/middleware.py               request IDs and the request log line
  api/deps.py                      gives routes the objects they need
  api/router.py                    combines the routes under /api/v1
  api/routes/health.py             the health check
  api/routes/items.py              the item endpoints
  schemas/common.py                page and error response models
  schemas/item.py                  item request and response models
  services/item_service.py         business rules for items
  repositories/item_repository.py  storage interface and in-memory version
tests/
  conftest.py                      shared fixtures: settings, app and client
  test_config.py                   settings loading
  test_health.py                   the health check
  test_errors.py                   the error format
  test_middleware.py               request IDs, logging and CORS
  test_items_api.py                item endpoints, tested over HTTP
  test_item_service.py             business rules, tested without HTTP
.github/workflows/ci.yml           checks that run on push and pull request
.env.example                       example settings
.dockerignore                      what may go into the Docker image
.gitignore                         files that git ignores
Dockerfile                         builds the production image
LICENSE                            the MIT license
Makefile                           short names for common commands
pyproject.toml                     settings for ruff, mypy, pytest and coverage
requirements.txt                   packages the app needs to run
requirements-dev.txt               the same, plus the development tools
```

The other `__init__.py` files are empty. They mark folders as Python packages.

## How a request flows through the layers

This is what happens when a client creates an item:

```mermaid
sequenceDiagram
    participant C as Client
    participant M as Middleware
    participant R as Route
    participant S as Service
    participant D as Repository

    C->>M: POST /api/v1/items
    Note over M: Choose a request ID
    M->>R: Pass the request on
    Note over R: Check the body against ItemCreate
    R->>S: create(data)
    S->>D: get_by_name(name)
    D-->>S: None, so the name is free
    S->>D: add(item)
    S-->>R: Item
    Note over R: Convert it to ItemRead
    R-->>M: 201 with a Location header
    Note over M: Add X-Request-ID and log one line
    M-->>C: Response
```

Each layer has one job:

- **Routes** handle HTTP: paths, status codes and headers.
- **Services** hold the business rules, such as "names are unique". They do not
  import FastAPI.
- **Repositories** store and find data. They make no decisions.

When something is wrong, the service raises an exception such as `NotFoundError`.
The handlers in `core/errors.py` turn it into a response, so routes need no
`try` blocks.

## Why it's built this way

**App factory.** `create_app()` builds a new app each time it is called. Tests use
this to get a fresh app with its own settings and its own empty store, so one test
cannot affect another.

**Layers.** When each layer has one job, you know where to look and where to add
code. You can test business rules without HTTP. You can also replace the in-memory
store with a database by writing one new class and changing one line in `main.py`.

**Separate schemas.** `ItemCreate`, `ItemUpdate` and `ItemRead` are different
because clients may not set everything they can read, such as `id` or `created_at`.
In a PATCH request, leaving a field out and sending null mean different things.
`ItemUpdate` keeps them apart.

**Settings.** All configuration is in one typed class that reads environment
variables. A wrong value stops the app at startup with a clear message, instead of
causing a problem later.

**One error shape.** Every error has the same JSON structure, so a client needs
only one piece of code to read errors. Unexpected errors are logged in full, but
the client sees only a general message, because details can reveal private data.

**Request IDs.** Every response has an `X-Request-ID` header, and the same ID is
in the log line and in any error body. When someone reports a problem, you can
search the logs for that ID. An incoming ID is used only if it is short and has
safe characters, because anything we log could otherwise be used to fake log lines.

**Decimal for money.** A float cannot store most decimal amounts exactly: in
Python, `0.1 + 0.2` gives `0.30000000000000004`. `Decimal` stores the exact value.
Prices are sent as strings in JSON, such as `"19.50"`, because many JSON readers
would turn a number back into a float.

**`async def` or `def`.** FastAPI runs `async def` endpoints one at a time on a
single thread, switching only at an `await` that really has to wait. The in-memory
store never waits, so no other request can run between checking a name and saving
the item. Use plain `def` for endpoints that call slow, blocking code, because
FastAPI runs those in separate threads.

## Endpoints

| Method | Path                 | Success                       | Errors        |
| ------ | -------------------- | ----------------------------- | ------------- |
| GET    | `/health`            | 200 with status, version, environment |  |
| POST   | `/api/v1/items`      | 201 with a `Location` header  | 409, 422      |
| GET    | `/api/v1/items`      | 200 with one page of items    | 422           |
| GET    | `/api/v1/items/{id}` | 200                           | 404, 422      |
| PATCH  | `/api/v1/items/{id}` | 200                           | 404, 409, 422 |
| DELETE | `/api/v1/items/{id}` | 204                           | 404, 422      |

The list accepts `limit` (1 to 100, default 20), `offset` (default 0) and `search`,
which matches part of the name and ignores case.

Create an item:

```bash
curl http://127.0.0.1:8000/api/v1/items \
  -H "Content-Type: application/json" \
  -d '{"name": "Desk lamp", "price": "19.50"}'
```

```json
{
  "id": "f0c6d057-ecb4-45e6-8270-3b1c4252105d",
  "name": "Desk lamp",
  "description": null,
  "price": "19.50",
  "in_stock": true,
  "created_at": "2027-01-01T17:20:55.898845Z",
  "updated_at": "2027-01-01T17:20:55.898845Z"
}
```

Run the same command again and you get a 409, in the shape that all errors use:

```json
{
  "error": {
    "code": "item_name_taken",
    "message": "An item named 'Desk lamp' already exists.",
    "details": null,
    "request_id": "ea2413fb-cd31-43d8-9965-12451071eeeb"
  }
}
```

For a 422, `details` is a list of the fields that were wrong.

## Configuration

Every setting has a default. To change one, set an environment variable, or copy
`.env.example` to `.env` and edit it. If both are set, the environment variable
wins.

| Variable       | Default           | Meaning                                               |
| -------------- | ----------------- | ----------------------------------------------------- |
| `APP_NAME`     | `fastapi-starter` | Title shown in the API docs                           |
| `ENVIRONMENT`  | `local`           | `local`, `test`, `staging` or `production`. Shown by `/health` |
| `LOG_LEVEL`    | `INFO`            | `DEBUG`, `INFO`, `WARNING` or `ERROR`                 |
| `CORS_ORIGINS` | `[]`              | Websites that may call the API from a browser         |

`CORS_ORIGINS` must be a JSON list, such as `["http://localhost:5173"]`. A
comma-separated list stops the app at startup, and so does `"*"`.

## How to add a new resource

This example adds categories. Use the matching item file as a guide for each step.

1. **Schemas.** In `app/schemas/category.py`, write `CategoryCreate`,
   `CategoryUpdate` and `CategoryRead`.
2. **Repository.** In `app/repositories/category_repository.py`, write the
   `Category` dataclass, the `CategoryRepository` protocol and an in-memory version.
3. **Service.** In `app/services/category_service.py`, write the business rules.
   Raise `NotFoundError` and `ConflictError` from `app/core/errors.py`.
4. **Store.** In `create_app()` in `app/main.py`, create the repository and save it
   as `app.state.category_repository`.
5. **Dependencies.** In `app/api/deps.py`, add `get_category_repository`,
   `get_category_service` and `CategoryServiceDep`.
6. **Routes.** In `app/api/routes/categories.py`, write the endpoints.
7. **Router.** In `app/api/router.py`, include the new router.
8. **Tests.** Add `tests/test_category_service.py` and
   `tests/test_categories_api.py`, then run `make check`.

## What is left out on purpose

This project is about structure. Each of these would add code that hides it, so
they will be separate projects:

- **Database and migrations.** Items are kept in memory and are lost when the app
  stops. Each server process would also have its own items, so run only one. With a
  database, add a unique constraint on the name, because requests can then overlap.
- **Authentication.** Anyone who can reach the API can change items.
- **Redis and Celery.** Nothing here is slow enough to need a cache or background
  jobs.
- **Docker Compose.** There is only one container to run.
- **Frontend.** The page at `/docs` is enough to try the API.

Some limits to know about:

- The requirements files pin the packages that this project uses directly. The
  packages that those depend on are not pinned, so they can change between installs.
- A 500 response has no CORS headers, because FastAPI creates it outside the
  middleware. A browser app on another origin sees a network error instead.
- The traceback of an unexpected error is logged twice: once by the app, with the
  request ID, and once by the server.

## License

[MIT](LICENSE)
