from fastapi import APIRouter, HTTPException, UploadFile
from sqlmodel import select
from database import SessionDep, supabase, BUCKET_NAME
from schemas import CreateFolder
from models import Folder, File
from storage3.exceptions import StorageApiError

router = APIRouter()

@router.post("/folders/create")
async def create_folder(folder: CreateFolder, session: SessionDep):
    folder = Folder(name=folder.name, subject_id=folder.subject_id, theme_id=folder.theme_id, owner_id=folder.owner_id)
    session.add(folder)
    session.commit()
    session.refresh(folder)
    return folder

@router.get("/folders/contents/{folder_id}")
async def get_folder_contents(folder_id: int, session: SessionDep):
    folder = session.exec(select(Folder).where(Folder.id == folder_id)).first()
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    files = session.exec(select(File).where(File.folder_id == folder_id)).all()
    subfolders = session.exec(select(Folder).where(Folder.parent_id == folder_id)).all()

    return {
        "files": files,
        "subfolders": subfolders
    }

@router.get("/folders/{owner_id}/{name}")
async def find_folder(owner_id: int, name: str, session: SessionDep):
    result = session.exec(select(Folder).where(Folder.owner_id == owner_id, Folder.name == name)).first()
    if not result:
        raise HTTPException(status_code=404, detail="Folder not found")
    return result


@router.post("/folders/{owner_id}/{name}/upload")
async def upload_task(name: str, owner_id: int, files: list[UploadFile], session: SessionDep):
    folder = session.exec(
        select(Folder).where(Folder.owner_id == owner_id, Folder.name == name)
    ).first()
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

    def delete_folder_recursive(f: Folder):
        subfolders = session.exec(select(Folder).where(Folder.parent_id == f.id)).all()
        for sub in subfolders:
            delete_folder_recursive(sub)

        files = session.exec(select(File).where(File.folder_id == f.id)).all()
        for file in files:
            try:
                res = supabase.storage.from_(BUCKET_NAME).remove([file.path])
            except StorageApiError:
                raise HTTPException(status_code=400, detail="Ошибка Supabase Storage")
            session.delete(file)
        session.delete(f)

    delete_folder_recursive(folder)
    session.commit()
    return {"ok": True}

@router.get("/get_folders/{owner_id}")
async def get_folders(owner_id: int, session: SessionDep):
    folders = session.exec(select(Folder).where(Folder.owner_id == owner_id)).all()
    return folders
