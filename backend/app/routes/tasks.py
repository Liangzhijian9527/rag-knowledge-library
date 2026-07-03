from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.rag_service import get_task, retry_task
from app.schemas import TaskPublic
from app.security import require_admin

router = APIRouter(prefix="/tasks", tags=["tasks"], dependencies=[Depends(require_admin)])


@router.get("/{task_id}", response_model=TaskPublic)
def show(task_id: str, db: Session = Depends(get_db)):
    return get_task(db, task_id)


@router.post("/{task_id}/retry", response_model=TaskPublic)
def retry(task_id: str, db: Session = Depends(get_db)):
    return retry_task(db, task_id)

