from fastapi import FastAPI
from contextlib import asynccontextmanager
from database import create_db_and_tables
from routers import users, attendance, rooms, folders, fill_tables

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables() # Действие при запуске приложения
    yield

app = FastAPI(lifespan=lifespan)

app.include_router(users.router)
app.include_router(attendance.router)
app.include_router(rooms.router)
app.include_router(folders.router)
app.include_router(fill_tables.router)
