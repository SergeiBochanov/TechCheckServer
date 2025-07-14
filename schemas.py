from pydantic import EmailStr, BaseModel
from datetime import date
from models import UserRole

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    fio: str
    role: UserRole
    group_id: int | None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class AttendanceData(BaseModel):
    subject_id: int
    date: date
    group_id: int
    user_id: int
    row_number: int
    seat_number: int

class CreateRoom(BaseModel):
    folder_id: int
    subject_id: int
    user_id: int
    exam_duration: int

class CreateFolder(BaseModel):
    name: str
    subject_id: int
    theme_id: int | None = None
    owner_id: int | None = None

class AddItemName(BaseModel):
    name: str
