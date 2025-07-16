from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlmodel import select
from database import SessionDep, supabase, BUCKET_NAME
from schemas import CreateFolder
from models import Folder, File, Subject
from storage3.exceptions import StorageApiError
import zipfile
import io

router = APIRouter()

@router.post("/folders/create")
async def create_folder(folder: CreateFolder, session: SessionDep):
    is_existing = session.exec(select(Folder).where(Folder.owner_id == folder.owner_id, Folder.name == folder.name)).first()
    if is_existing:
        raise HTTPException(status_code=409, detail="Папка уже существует")
    folder = Folder(name=folder.name, subject_id=folder.subject_id, theme_id=folder.theme_id, owner_id=folder.owner_id)
    session.add(folder)
    session.commit()
    session.refresh(folder)
    return folder

@router.get("/folder/get/{folder_id}")
async def get_folder_contents(folder_id: int, session: SessionDep):
    folder = session.exec(select(Folder).where(Folder.id == folder_id)).first()
    if not folder:
        raise HTTPException(status_code=404, detail="Папка не найдена")

    return folder

@router.get("/folders/contents/{folder_id}")
async def get_folder_contents(folder_id: int, session: SessionDep):
    folder = session.exec(select(Folder).where(Folder.id == folder_id)).first()
    if not folder:
        raise HTTPException(status_code=404, detail="Папка не найдена")

    files = session.exec(select(File).where(File.folder_id == folder_id)).all()
    return files

@router.get("/folders/{owner_id}/{name}")
async def find_folder(owner_id: int, name: str, session: SessionDep):
    result = session.exec(select(Folder).where(Folder.owner_id == owner_id, Folder.name == name)).first()
    if not result:
        raise HTTPException(status_code=404, detail="Папка не найдена")
    return result


@router.post("/folders/{owner_id}/{name}/upload")
async def upload_task(name: str, owner_id: int, files: list[UploadFile], session: SessionDep):
    folder = session.exec(select(Folder).where(Folder.owner_id == owner_id, Folder.name == name)).first()
    if not folder:
        raise HTTPException(status_code=404, detail="Папка не найдена")

    for file in files:
        existing = session.exec(
            select(File).where(File.folder_id == folder.id, File.name == file.filename)
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail=f"Файл '{file.filename}' уже существует")

        content = await file.read()
        file_key = f"{folder.id}/{file.filename}"

        try:
            supabase.storage.from_(BUCKET_NAME).upload(file_key, content)
        except StorageApiError:
            raise HTTPException(status_code=400, detail="Ошибка Supabase Storage")

        new_file = File(
            path=file_key,
            name=file.filename,
            folder_id=folder.id
        )
        session.add(new_file)

    session.commit()
    return {"ok": True}


@router.delete("/files/{file_id}")
async def delete_file(file_id: int, session: SessionDep):
    file = session.get(File, file_id)
    if not file:
        raise HTTPException(status_code=404, detail="Файл не найден")

    try:
        res = supabase.storage.from_(BUCKET_NAME).remove([file.path])
    except StorageApiError:
        raise HTTPException(status_code=400, detail="Ошибка Supabase Storage")

    session.delete(file)
    session.commit()
    return {"ok": True}


@router.delete("/folders/{folder_id}")
async def delete_folder(folder_id: int, session: SessionDep):
    folder = session.get(Folder, folder_id)
    if not folder:
        raise HTTPException(status_code=404, detail="Папка не найдена")

    files = session.exec(select(File).where(File.folder_id == folder.id)).all()
    for file in files:
        try:
            res = supabase.storage.from_(BUCKET_NAME).remove([file.path])
        except StorageApiError:
            raise HTTPException(status_code=400, detail="Ошибка Supabase Storage")
        session.delete(file)
    session.delete(folder)

    session.commit()
    return {"ok": True}

@router.get("/get_folders/{owner_id}")
async def get_folders(owner_id: int, session: SessionDep):
    folders = session.exec(select(Folder).where(Folder.owner_id == owner_id, Folder.theme_id == None)).all()
    return folders

@router.get("/subject/folders/{owner_id}/{subj_name}")
async def get_folder_contents(owner_id: int, subj_name: str, session: SessionDep):
    subject = session.exec(select(Subject).where(Subject.name == subj_name)).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")
    folders = session.exec(select(Folder).where(Folder.subject_id == subject.id, Folder.owner_id == owner_id, Folder.theme_id == None)).all()
    return folders

@router.get("/download_folder/{folder_id}")
async def download_folder(folder_id: int, session: SessionDep):
    files = session.exec(select(File).where(File.folder_id == folder_id)).all()
    if not files:
        raise HTTPException(404, "Файлы не найдены")

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for file in files:
            try:
                file_content = supabase.storage.from_(BUCKET_NAME).download(file.path)
                zip_file.writestr(file.name, file_content)
            except:
                continue

    zip_buffer.seek(0)
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=solutions_{folder_id}.zip"}
    )
