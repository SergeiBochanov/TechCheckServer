from fastapi import HTTPException, APIRouter
from sqlmodel import select
from database import SessionDep, supabase, BUCKET_NAME
from schemas import CreateRoom
from models import Room, User, UserRole, Attendance, File, TaskAssignment
from auth import generate_room_code
from datetime import date
from assign_variants import assign_tasks
from pathlib import Path

router = APIRouter()

@router.post("/rooms/create")
async def create_room(data: CreateRoom, session: SessionDep):
    code = generate_room_code(session)
    room = Room(
        code=code,
        folder_id=data.folder_id,
        subject_id=data.subject_id,
        user_id=data.user_id,
        exam_duration=data.exam_duration
    )
    session.add(room)
    session.commit()
    session.refresh(room)
    return room

@router.get("/rooms/{code}/{user_id}")
async def join_room(code: str, user_id: int, session: SessionDep):
    room = session.exec(select(Room).where(Room.code == code)).first()
    if not room:
        raise HTTPException(status_code=404, detail="Комната не найдена")

    user = session.exec(select(User).where(User.id == user_id)).first()
    if user.role != UserRole.student:
        return room

    today = date.today()
    attendances = session.exec(
        select(Attendance).where(
            Attendance.subject_id == room.subject_id,
            Attendance.date == today
        )
    ).all()

    user_attendance = session.exec(select(Attendance).where(
        Attendance.subject_id == room.subject_id,
        Attendance.date == today,
        Attendance.user_id == user_id
    )).first()
    if not user_attendance:
        raise HTTPException(status_code=403, detail="Вы не зарегистрированы на этом занятии")
    
    current_assignments = session.exec(select(TaskAssignment).where(TaskAssignment.room_id == room.id)).all()
    assignment = {a.user_id: a.file_path for a in current_assignments}

    user_ids_in_attendance = {a.user_id for a in attendances}
    assigned_user_ids = set(assignment.keys())
    new_user_ids = user_ids_in_attendance - assigned_user_ids

    files = session.exec(select(File).where(File.folder_id == room.folder_id)).all()
    if not files:
        raise HTTPException(status_code=404, detail="Нет доступных вариантов")

    file_paths = [file.path for file in files]

    new_assignments = assign_tasks(attendances, file_paths, existing_assignment=assignment, to_assign=new_user_ids)
    assignment.update(new_assignments)

    for uid in new_user_ids:
        new_assign = TaskAssignment(room_id=room.id, user_id=uid, file_path=assignment[uid])
        session.add(new_assign)
    session.commit()

    assigned_path = assignment.get(user_id)

    if not assigned_path:
        raise HTTPException(status_code=500, detail="Не удалось назначить вариант")
    
    signed_url = supabase.storage.from_(BUCKET_NAME).create_signed_url(assigned_path, 600)

    return {"ok": True, "download_url": signed_url["signedUrl"]}

@router.delete("/rooms/{room_id}")
async def delete_room(code: str, session: SessionDep):
    room = session.exec(select(Room).where(Room.code == code)).first()
    if not room:
        raise HTTPException(status_code=404, detail="Комната не найдена")
    session.delete(room)
    session.commit()
    return {"ok": True}

@router.get("/rooms/get/{code}")
async def get_room(code: str, session: SessionDep):
    room = session.exec(select(Room).where(Room.code == code)).first()
    if not room:
        raise HTTPException(status_code=404, detail="Комната не найдена")
    return room
