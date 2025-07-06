from fastapi import HTTPException, APIRouter
from sqlmodel import select
from database import SessionDep
from schemas import UserRegister, UserLogin
from models import User
from auth import hash_password, verify_password

router = APIRouter()

@router.post("/register")
async def register(user: UserRegister, session: SessionDep):
    existing_user = session.exec(select(User).where(User.email == user.email)).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже зарегистрирован")
    hashed_password = hash_password(user.password)
    new_user = User(
        email=user.email,
        hashed_password=hashed_password,
        fio=user.fio,
        role = user.role
    )
    session.add(new_user)
    session.commit()
    session.refresh(new_user)
    return new_user

@router.post("/login")
async def login(user: UserLogin, session: SessionDep):
    db_user = session.exec(select(User).where(User.email == user.email)).first()
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    return {"ok": True}