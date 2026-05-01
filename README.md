# Team Task Manager (Full-Stack Assignment)

A simple full-stack web app where teams can create projects, assign tasks, and track progress.

## Tech Stack
- Backend: FastAPI + SQLModel + SQLite
- Auth: JWT bearer token
- Frontend: Minimal HTML/JS demo client
- Deployment target: Railway (backend + static frontend)

## Features Implemented
- Signup/Login (JWT)
- Create project (creator becomes Admin)
- Add members to project (Admin only)
- Create tasks with title, description, due date, priority (Admin only)
- Task status updates: To Do / In Progress / Done
- Member access: can view/update only assigned tasks
- Dashboard stats:
  - total tasks
  - tasks by status
  - tasks per user
  - overdue tasks

## Project Structure
- `backend/app/main.py` - API, models, auth, business logic
- `backend/requirements.txt` - dependencies
- `frontend/index.html` - simple demo UI
- `frontend/app.js` - health check call

## Local Setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Open `frontend/index.html` in browser for minimal check.

## API Endpoints
- `POST /auth/signup`
- `POST /auth/login`
- `POST /projects`
- `GET /projects`
- `POST /projects/{project_id}/members`
- `POST /projects/{project_id}/tasks`
- `GET /projects/{project_id}/tasks`
- `PATCH /tasks/{task_id}/status`
- `GET /dashboard`
- `GET /health`

## Railway Deployment (Mandatory)
1. Push repository to GitHub.
2. Create Railway project.
3. Add a service for backend from repo root with start command:
   `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`
4. Add env var:
   - `SECRET_KEY=your-strong-secret`
5. (Optional) Serve `frontend/` as static site using Railway static deployment or a second service.
6. Use deployed backend URL in frontend.

## Demo Video Checklist (2–5 min)
- Signup and login
- Create project
- Add member
- Create/assign task
- Member updates status
- Dashboard metrics

