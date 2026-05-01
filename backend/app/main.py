from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from sqlmodel import Field, Relationship, SQLModel, Session, create_engine, select

SECRET_KEY = "change-me-in-env"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

engine = create_engine("sqlite:///./task_manager.db", connect_args={"check_same_thread": False})
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


class UserProjectLink(SQLModel, table=True):
    user_id: Optional[int] = Field(default=None, foreign_key="user.id", primary_key=True)
    project_id: Optional[int] = Field(default=None, foreign_key="project.id", primary_key=True)


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: EmailStr = Field(unique=True, index=True)
    hashed_password: str


class Project(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    description: str = ""
    admin_id: int = Field(foreign_key="user.id")


class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    description: str
    due_date: date
    priority: str
    status: str = "To Do"
    project_id: int = Field(foreign_key="project.id")
    assigned_to: int = Field(foreign_key="user.id")
    created_by: int = Field(foreign_key="user.id")


class SignupIn(BaseModel):
    name: str
    email: EmailStr
    password: str


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ProjectIn(BaseModel):
    name: str
    description: str = ""


class MemberIn(BaseModel):
    user_id: int


class TaskIn(BaseModel):
    title: str
    description: str
    due_date: date
    priority: str
    assigned_to: int


class TaskStatusIn(BaseModel):
    status: str


app = FastAPI(title="Team Task Manager API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme), session: Session = Depends(get_session)) -> User:
    credentials_exception = HTTPException(status_code=401, detail="Could not validate credentials")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError as exc:
        raise credentials_exception from exc

    user = session.get(User, int(user_id))
    if not user:
        raise credentials_exception
    return user


def ensure_project_member(session: Session, project_id: int, user_id: int) -> bool:
    link = session.get(UserProjectLink, (user_id, project_id))
    return link is not None


@app.on_event("startup")
def on_startup():
    create_db_and_tables()


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/auth/signup")
def signup(payload: SignupIn, session: Session = Depends(get_session)):
    exists = session.exec(select(User).where(User.email == payload.email)).first()
    if exists:
        raise HTTPException(status_code=400, detail="Email already exists")

    user = User(name=payload.name, email=payload.email, hashed_password=get_password_hash(payload.password))
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"id": user.id, "name": user.name, "email": user.email}


@app.post("/auth/login")
def login(payload: LoginIn, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == payload.email)).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token({"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "name": user.name}}


@app.post("/projects")
def create_project(payload: ProjectIn, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    project = Project(name=payload.name, description=payload.description, admin_id=current_user.id)
    session.add(project)
    session.commit()
    session.refresh(project)
    session.add(UserProjectLink(user_id=current_user.id, project_id=project.id))
    session.commit()
    return project


@app.get("/projects")
def list_projects(current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    links = session.exec(select(UserProjectLink).where(UserProjectLink.user_id == current_user.id)).all()
    project_ids = [l.project_id for l in links]
    if not project_ids:
        return []
    return session.exec(select(Project).where(Project.id.in_(project_ids))).all()


@app.post("/projects/{project_id}/members")
def add_member(project_id: int, payload: MemberIn, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    if project.admin_id != current_user.id:
        raise HTTPException(403, "Only admin can add members")
    if not session.get(User, payload.user_id):
        raise HTTPException(404, "User not found")
    if ensure_project_member(session, project_id, payload.user_id):
        return {"message": "Already member"}
    session.add(UserProjectLink(user_id=payload.user_id, project_id=project_id))
    session.commit()
    return {"message": "Member added"}


@app.post("/projects/{project_id}/tasks")
def create_task(project_id: int, payload: TaskIn, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    if project.admin_id != current_user.id:
        raise HTTPException(403, "Only admin can create tasks")
    if not ensure_project_member(session, project_id, payload.assigned_to):
        raise HTTPException(400, "Assignee must be a project member")
    task = Task(**payload.model_dump(), project_id=project_id, created_by=current_user.id)
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@app.get("/projects/{project_id}/tasks")
def list_tasks(project_id: int, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    if not ensure_project_member(session, project_id, current_user.id):
        raise HTTPException(403, "Not project member")
    query = select(Task).where(Task.project_id == project_id)
    if project.admin_id != current_user.id:
        query = query.where(Task.assigned_to == current_user.id)
    return session.exec(query).all()


@app.patch("/tasks/{task_id}/status")
def update_task_status(task_id: int, payload: TaskStatusIn, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    project = session.get(Project, task.project_id)
    if project.admin_id != current_user.id and task.assigned_to != current_user.id:
        raise HTTPException(403, "Not allowed")
    if payload.status not in ["To Do", "In Progress", "Done"]:
        raise HTTPException(400, "Invalid status")
    task.status = payload.status
    session.add(task)
    session.commit()
    return {"message": "Status updated"}


@app.get("/dashboard")
def dashboard(current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    links = session.exec(select(UserProjectLink).where(UserProjectLink.user_id == current_user.id)).all()
    project_ids = [l.project_id for l in links]
    if not project_ids:
        return {"total_tasks": 0, "tasks_by_status": {}, "tasks_per_user": {}, "overdue_tasks": 0}

    tasks = session.exec(select(Task).where(Task.project_id.in_(project_ids))).all()
    status_count = {"To Do": 0, "In Progress": 0, "Done": 0}
    tasks_per_user = {}
    overdue = 0
    today = date.today()

    for t in tasks:
        status_count[t.status] = status_count.get(t.status, 0) + 1
        tasks_per_user[str(t.assigned_to)] = tasks_per_user.get(str(t.assigned_to), 0) + 1
        if t.due_date < today and t.status != "Done":
            overdue += 1

    return {
        "total_tasks": len(tasks),
        "tasks_by_status": status_count,
        "tasks_per_user": tasks_per_user,
        "overdue_tasks": overdue,
    }
