from fastapi import HTTPException, APIRouter
from sqlmodel import select
from datetime import date
from sqlalchemy.orm import selectinload
from database import SessionDep
from schemas import AttendanceData
from models import Subject, Attendance, Group

router = APIRouter()

#Проблема с тем, что могут быть 2 пары подряд в одной и той же аудитории
@router.post("/attend")
async def attend(data: AttendanceData, session: SessionDep):
    existing_attendance = session.exec(select(Attendance).where(
        Attendance.user_id == data.user_id,
        Attendance.date == data.date,
        Attendance.subject_id == data.subject_id
    )).first()
    if existing_attendance:
        raise HTTPException(status_code=400, detail="Этот пользователь уже отмечен")
    
    seat_taken = session.exec(select(Attendance).where(
        Attendance.row_number == data.row_number,
        Attendance.seat_number == data.seat_number,
        Attendance.date == data.date,
        Attendance.group_id == data.group_id,
        Attendance.subject_id == data.subject_id
    )).first()
    if seat_taken:
        raise HTTPException(status_code=400, detail="Это место уже занято")

    new_attendance = Attendance(
        subject_id=data.subject_id,
        date=data.date,
        group_id=data.group_id,
        user_id=data.user_id,
        row_number=data.row_number,
        seat_number=data.seat_number
    )
    session.add(new_attendance)
    session.commit()
    session.refresh(new_attendance)
    return new_attendance

@router.get("/attendance")
async def get_attendance(subject_name: str, group_name: str, date: date, session: SessionDep):
    subject = session.exec(select(Subject).where(Subject.name == subject_name)).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")

    group = session.exec(select(Group).where(Group.name == group_name)).first()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")

    result = session.exec(select(Attendance).where(
        Attendance.subject_id == subject.id,
        Attendance.group_id == group.id,
        Attendance.date == date
    ).options(selectinload(Attendance.user))).all()

    return [person.user.fio for person in result]