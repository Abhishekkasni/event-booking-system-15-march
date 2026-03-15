# Event Booking System

A backend REST API for an event booking system built with FastAPI. Supports two user roles: Event Organizers and Customers.

## Live Demo

https://your-app-name.onrender.com/docs

## Tech Stack

- **FastAPI** — Python web framework for building the REST API
- **PostgreSQL** — Primary database, hosted on Render free tier
- **SQLAlchemy** — ORM for database interactions
- **Alembic** — Database migration tool
- **Celery** — Distributed task queue for background jobs
- **Redis** — Message broker for Celery, hosted on Render Key Value store
- **JWT (python-jose)** — Authentication via JSON Web Tokens
- **passlib + bcrypt** — Password hashing
- **pydantic-settings** — Environment variable management
- **uv** — Python package manager

## Design Decisions

### Why FastAPI?
FastAPI is async-native, has automatic Swagger UI generation, and built-in Pydantic validation. It is the most practical choice for building a well-documented REST API quickly.

### Why PostgreSQL over SQLite?
SQLite was considered for simplicity but Render's filesystem is ephemeral — data would be wiped on every redeploy. Render's managed PostgreSQL free tier is persistent, supports concurrent connections from both the API server and Celery worker, and is production-grade.

### Why Celery over FastAPI BackgroundTasks?
FastAPI's built-in BackgroundTasks runs in the same process as the API. If the server crashes mid-task, the job is lost. Celery persists tasks in Redis and runs them in a completely separate worker process, which is the proper production pattern for async background jobs. For local development, we use `task_always_eager=True` so tasks run inline without needing a local Redis instance.

### Why Redis as the Celery broker?
Redis is lightweight, fast, and Render offers it as a free managed service called Key Value. It acts as the message queue between the FastAPI app and the Celery worker.

### Authentication
JWT-based stateless authentication. The token payload contains the user's ID and role, so every request can be authorized without an extra database lookup. Passwords are hashed using bcrypt via passlib.

### Role-Based Access Control
Two roles: organizer and customer. Role is stored in the database and embedded in the JWT token. FastAPI dependencies (require_organizer, require_customer) guard each endpoint and return a 403 if the role does not match.

### Database Schema
Four tables:
- **users** — stores email, hashed password, and role
- **events** — stores event details with a foreign key to the organizer user
- **bookings** — links customers to events with seat count
- **notifications** — stores in-app notifications per user with a read/unread status

### Seat Inventory Management
Events have a capacity and a seats_left field. Every booking decrements seats_left and rejects with a 409 Conflict if there are not enough seats available. This prevents overbooking.

### Background Tasks
Three Celery tasks handle all async notifications:
1. **send_booking_confirmation** — triggered when a customer books tickets. Saves a notification to the database and prints a simulated email to the console.
2. **send_event_update_notification** — triggered when an organizer updates an event. Notifies all customers who have booked that event.
3. **send_event_cancellation_notification** — triggered when an organizer deletes an event. Notifies all affected customers before the event is removed.

### Notifications Endpoint
Notifications are not just console logs. They are stored in the database and exposed via API so customers can fetch their notifications and mark them as read. This makes the background task output verifiable through the API itself.

### Pagination
The GET /events endpoint supports skip and limit query parameters for pagination. This is standard practice for any list endpoint and prevents performance issues as data grows.

### Business Logic Guards
- An organizer cannot book their own event
- Only the organizer who created an event can update or delete it
- Overbooking is rejected with a clear error message

## API Endpoints

### Auth
- POST /auth/register — Register as organizer or customer
- POST /auth/login — Login and receive JWT token

### Events
- GET /events/ — List all events (public, paginated)
- GET /events/{id} — Get single event (public)
- POST /events/ — Create event (organizer only)
- PUT /events/{id} — Update event (organizer only, notifies bookers)
- DELETE /events/{id} — Delete event (organizer only, notifies bookers)

### Bookings
- POST /bookings/ — Book tickets for an event (customer only)
- GET /bookings/my — View my bookings (customer only)

### Notifications
- GET /notifications/my — View my notifications (authenticated)
- PATCH /notifications/{id}/read — Mark notification as read (authenticated)

## Local Setup

1. Clone the repository
2. Install uv if not already installed
3. Run `uv sync` to install dependencies
4. Copy `.env.example` to `.env` and fill in your values
5. Run `uv run alembic upgrade head` to create database tables
6. Run `uv run uvicorn app.main:app --reload` to start the server
7. Visit http://127.0.0.1:8000/docs

## Environment Variables
```
DATABASE_URL=postgresql://user:password@host:5432/dbname
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REDIS_URL=redis://your-redis-url
ENVIRONMENT=development
```

## Deployment

Deployed on Render using two services from the same repository:
- **Web Service** — runs the FastAPI app via uvicorn
- **Background Worker** — runs the Celery worker

The Procfile defines both process types:
```
web: uvicorn app.main:app --host 0.0.0.0 --port $PORT
worker: celery -A app.tasks.celery_app.celery_app worker --loglevel=info --pool=solo
```