from fastapi import HTTPException, APIRouter
from sqlmodel import select
from datetime import datetime
from sqlalchemy.orm import selectinload
from database import SessionDep
from schemas import AttendanceData
from models import Subject, Attendance, Group

router = APIRouter()

@router.post("/attend")
async def attend(data: AttendanceData, session: SessionDep):
    existing_attendance = session.exec(select(Attendance).where(
        Attendance.user_id == data.user_id,
        Attendance.datetime == data.datetime
    )).first()
    # if existing_attendance:
    #     raise HTTPException(status_code=400, detail="Этот пользователь уже отмечен")
    
    # seat_taken = session.exec(select(Attendance).where(
    #     Attendance.row_number == data.row_number,
    #     Attendance.seat_number == data.seat_number,
    #     Attendance.datetime == data.datetime,
    #     Attendance.group_id == data.group_id
    # )).first()
    # if seat_taken:
    #     raise HTTPException(status_code=400, detail="Это место уже занято")

    new_attendance = Attendance(
        datetime=data.datetime,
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
async def get_attendance(group_name: str, datetime_from: datetime, datetime_to: datetime, session: SessionDep):
    group = session.exec(select(Group).where(Group.name == group_name)).first()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")

    result = session.exec(select(Attendance).where(
        Attendance.group_id == group.id,
        Attendance.datetime >= datetime_from,
        Attendance.datetime <= datetime_to
    ).options(selectinload(Attendance.user))).all()

    return [person.user.fio for person in result]