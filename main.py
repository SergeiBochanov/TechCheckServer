from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from database import create_db_and_tables
from routers import users, attendance, rooms, folders, fill_tables
from pathlib import Path

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables() # Действие при запуске приложения
    yield

app = FastAPI(lifespan=lifespan)

uploads_path = Path.cwd() / "uploads"
uploads_path.mkdir(parents=True, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")

app.include_router(users.router)
app.include_router(attendance.router)
app.include_router(rooms.router)
app.include_router(folders.router)
app.include_router(fill_tables.router)
