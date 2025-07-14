from typing import List
from sqlmodel import SQLModel, Field, Relationship
from pydantic import EmailStr
from datetime import date
from enum import Enum

class Group(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str

    attendances: List["Attendance"] = Relationship(back_populates="group")
    users: List["User"] = Relationship(back_populates="group")

class UserRole(str, Enum):
    student = "student"
    teacher = "teacher"

class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: EmailStr
    hashed_password: str
    fio: str
    role: UserRole
    group_id: int | None = Field(foreign_key="group.id")

    attendances: List["Attendance"] = Relationship(back_populates="user")
    rooms: List["Room"] = Relationship(back_populates="user")
    folders: List["Folder"] = Relationship(back_populates="owner")
    assignments: List["TaskAssignment"] = Relationship(back_populates="user")
    group: Group = Relationship(back_populates="users")

class Subject(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str

    attendances: List["Attendance"] = Relationship(back_populates="subject")
    rooms: List["Room"] = Relationship(back_populates="subject")
    folders: List["Folder"] = Relationship(back_populates="subject")

class Attendance(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    subject_id: int = Field(foreign_key="subject.id")
    date: date
    group_id: int = Field(foreign_key="group.id")
    user_id: int = Field(foreign_key= "user.id")
    row_number: int
    seat_number: int

    subject: Subject = Relationship(back_populates="attendances")
    group: Group = Relationship(back_populates="attendances")
    user: User = Relationship(back_populates="attendances")

class Folder(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    subject_id: int | None = Field(foreign_key="subject.id")
    theme_id: int | None = Field(default=None, foreign_key="folder.id")
    owner_id: int | None = Field(default=None, foreign_key="user.id")

    files: List["File"] = Relationship(back_populates="folder")
    rooms: List["Room"] = Relationship(back_populates="folder")
    owner: User = Relationship(back_populates="folders")
    subject: Subject = Relationship(back_populates="folders")

class File(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    path: str
    name: str
    folder_id: int = Field(foreign_key="folder.id")

    folder: Folder = Relationship(back_populates="files")

class Room(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    code: str
    folder_id: int = Field(foreign_key="folder.id")
    subject_id: int = Field(foreign_key="subject.id")
    user_id: int = Field(foreign_key="user.id")
    exam_duration: int

    folder: Folder = Relationship(back_populates="rooms")
    subject: Subject = Relationship(back_populates="rooms")
    user: User = Relationship(back_populates="rooms")
    assignments: List["TaskAssignment"] = Relationship(back_populates="room")

class TaskAssignment(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    room_id: int = Field(foreign_key="room.id")
    user_id: int = Field(foreign_key="user.id")
    file_path: str

    room: Room = Relationship(back_populates="assignments")
    user: User = Relationship(back_populates="assignments")
