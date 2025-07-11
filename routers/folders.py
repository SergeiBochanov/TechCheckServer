import os
from fastapi import APIRouter, HTTPException, UploadFile
from sqlmodel import select
from pathlib import Path
from database import SessionDep
from schemas import CreateFolder
from models import Folder, File

router = APIRouter()

@router.post("/folders/create")
async def create_folder(folder: CreateFolder, session: SessionDep):
    folder = Folder(name=folder.name, parent_id=folder.parent_id, owner_id=folder.owner_id)
    session.add(folder)
    session.commit()
    session.refresh(folder)
    return folder

@router.get("/folders/{owner_id}/{name}")
async def find_folder(owner_id: int, name: str, session: SessionDep):
    result = session.exec(select(Folder).where(Folder.owner_id == owner_id, Folder.name == name)).first()
    if not result:
        raise HTTPException(status_code=404, detail="Folder not found")
    return result

@router.get("/folders/{folder_id}/contents")
async def get_folder_contents(folder_id: int, session: SessionDep):
    folder = session.get(Folder, folder_id)
    if not folder:
        raise HTTPException(status_code=404, detail="Папка не найдена")

    files = session.exec(select(File).where(File.folder_id == folder_id)).all()
    subfolders = session.exec(select(Folder).where(Folder.parent_id == folder_id)).all()

    return {
        "files": files,
        "subfolders": subfolders
    }

@router.post("/folders/{folder_id}/upload")
async def upload_task(folder_id: int, files: list[UploadFile], session: SessionDep):
    folder = session.get(Folder, folder_id)
    if not folder:
        raise HTTPException(status_code=404, detail="Папка не найдена")
    
    base_folder_path = Path.cwd() / "uploads"
    folder_path = base_folder_path / str(folder_id)
    folder_path.mkdir(parents=True, exist_ok=True)

    for file in files:
        file_location = os.path.join(folder_path, file.filename)
        
        with open(file_location, "wb") as f:
            content = await file.read()
            f.write(content)
        
        new_file = File(
            path=file_location,
            name=file.filename,
            folder_id=folder_id
        )
        session.add(new_file)
        session.commit()
        session.refresh(new_file)
    return {"ok": True}

@router.delete("/files/{file_id}")
async def delete_file(file_id: int, session: SessionDep):
    file = session.get(File, file_id)
    if not file:
        raise HTTPException(status_code=404, detail="Файл не найден")

    if file.path and os.path.exists(file.path):
        os.remove(file.path)

    session.delete(file)
    session.commit()
    return {"ok": True}

#Не удаляет на сервере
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
            session.delete(file)
        session.delete(f)
        
    delete_folder_recursive(folder)
    session.commit()
    return {"ok": True}