# Library Management API

A REST API for a simple library system, built with FastAPI and PostgreSQL. Subscribed users receive an in-app notification when a new book is added.

## Tech stack

- Python (version in `.python-version`) and FastAPI
- PostgreSQL, SQLAlchemy 2.0 (async, psycopg) and Alembic
- Pydantic v2
- RabbitMQ (aio-pika) for publish-subscribe
- Redis for caching
- uv for dependency management

## Prerequisites

- [uv](https://docs.astral.sh/uv/)
- PostgreSQL
- Docker (for RabbitMQ and Redis)

## Setup

1. Clone the repository and install dependencies:

   ```bash
   git clone https://github.com/Sygmha-T/Library_api.git
   cd Library_api
   uv sync
   ```

2. Start RabbitMQ and Redis:

   ```bash
   docker run -d --name rabbitmq -p 5672:5672 -p 15672:15672 rabbitmq:4-management
   docker run -d --name redis -p 6379:6379 redis:alpine
   ```

3. Create an empty PostgreSQL database:

   ```sql
   CREATE DATABASE library_v2;
   ```

4. Copy `.env.example` to `.env` and set your database password:

   ```bash
   cp .env.example .env
   ```

5. Apply the migrations:

   ```bash
   uv run alembic upgrade head
   ```

## Running

Start the API:

```bash
uv run uvicorn app.main:app --reload
```

In a second terminal, start the notification consumer:

```bash
uv run python -m app.subscriber
```

Swagger UI is at http://127.0.0.1:8000/docs.

## Trying the notifications

1. Create a user with `POST /users`.
2. Subscribe the user with `POST /users/{user_id}/subscribe`.
3. Add a book with `POST /books`.
4. View the result with `GET /users/{user_id}/notifications`.

## Design decisions

- **Publish-subscribe:** after a book is committed, the API publishes an event to a durable fanout exchange (`book_events`). The consumer saves one notification per subscriber. Other consumers can bind their own queues without changing the API.
- **Notification failures:** if RabbitMQ is unavailable, the book is still saved and the failure is printed.
- **Caching:** cached reads expire after 60 seconds and are cleared when the data changes. If Redis is unavailable, the API reads from the database.
- **Dependency injection:** database sessions and the cache are provided through FastAPI's `Depends`.
- **Publishers:** a book may have no publisher. Deleting a publisher keeps its books and removes the link.
- **Errors:** full details are logged on the server, while clients receive a general message for unexpected errors.

## Assumptions

- A book has at most one publisher.
- Notifications are stored in the database; no email is sent.
- There is no authentication.

## Known limitations and future work

- Author management (full CRUD with a book-to-author relationship) is not complete.
- An event can be lost if RabbitMQ is down when a book is added. An outbox table would fix this.
- Events published before the consumer's queue first exists are not delivered.
- There are no automated tests yet.
- The code would benefit from a fuller split into routers, services and schemas.