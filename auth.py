import random
from sqlmodel import select
from passlib.context import CryptContext
from models import Room

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def generate_room_code(session, length=6):
    while True:
        code = ''.join(random.choices('0123456789', k=length))
        existing = session.exec(select(Room).where(Room.code == code)).first()
        if not existing:
            return code