from fastapi import APIRouter, HTTPException
from sqlmodel import select
from database import SessionDep
from schemas import AddItemName
from models import Subject, Group

router = APIRouter()

@router.post("/add/subject")
async def add_subject(subject: AddItemName, session: SessionDep):
    existing_subj = session.exec(select(Subject).where(Subject.name == subject.name)).first()
    if existing_subj:
        raise HTTPException(status_code=400, detail="Такой предмет уже добавлен")
    new_subject = Subject(
        name = subject.name
    )
    session.add(new_subject)
    session.commit()
    session.refresh(new_subject)
    return new_subject

@router.get("/subject/{name}")
async def get_subject(name: str, session: SessionDep):
    result = session.exec(select(Subject).where(Subject.name == name)).first()
    if not result:
        raise HTTPException(status_code=404, detail="Такого предмета нет")
    return result

@router.post("/add/group")
async def add_group(group: AddItemName, session: SessionDep):
    existing_group = session.exec(select(Group).where(Group.name == group.name)).first()
    if existing_group:
        raise HTTPException(status_code=400, detail="Такая группа уже добавлена")
    new_group = Group(
        name = group.name
    )
    session.add(new_group)
    session.commit()
    session.refresh(new_group)
    return new_group

@router.get("/groups_list")
async def groups_list(session: SessionDep):
    groups = session.exec(select(Group)).all()
    return [group.name for group in groups]

@router.get("/subjects_list")
async def subjects_list(session: SessionDep):
    subjects = session.exec(select(Subject)).all()
    return [subject.name for subject in subjects]

@router.get("/get_group/{group_id}")
async def get_group(group_id: int, session: SessionDep):
    group = session.get(Group, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group

@router.get("/get_subject/{subject_id}")
async def get_group(subject_id: int, session: SessionDep):
    subject = session.get(Subject, subject_id)
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    return subject
