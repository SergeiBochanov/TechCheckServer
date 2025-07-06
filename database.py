from sqlmodel import create_engine, Session, SQLModel
from typing import Annotated
from fastapi import Depends

engine = create_engine("postgresql+psycopg2://scott:12345@localhost/mydatabase")

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

SessionDep = Annotated[Session, Depends(get_session)]
