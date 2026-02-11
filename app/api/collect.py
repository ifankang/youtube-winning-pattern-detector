from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional, Any, Dict
from datetime import datetime, timedelta
import uuid
from pydantic import BaseModel

from app.db.session import get_db
from app.db.models import Run, Video, Template
from app.services.youtube_collector import collect_youtube_data

router = APIRouter()

# --- Pydantic Models ---
class CollectRequest(BaseModel):
    keyword: str
    force_refresh: bool = False

class CollectResponse(BaseModel):
    job_id: uuid.UUID
    status: str
    cached: bool
    result: Optional[Dict[str, Any]] = None

class VideoObject(BaseModel):
    source: str
    rank: int
    title: str
    channel_name: str
    video_id: str
    video_url: str
    views_raw: str
    views_num: Optional[int]
    published_raw: Optional[str]
    duration_raw: Optional[str]

class TemplateObject(BaseModel):
    template_text: str
    example_1: str
    example_2: str

class StatusResponse(BaseModel):
    job_id: uuid.UUID
    keyword: str
    status: str
    hl: str = "id"
    gl: str = "ID"
    search_top: List[VideoObject]
    people_also_watched_top: List[VideoObject]
    related_fallback_top: List[VideoObject]
    templates: List[TemplateObject]
    error_message: Optional[str] = None

# --- Helper to format response ---
def format_run_response(run: Run):
    search_top = [
        VideoObject(
            source=v.source_type,
            rank=v.rank,
            title=v.title,
            channel_name=v.channel_name,
            video_id=v.video_id,
            video_url=v.video_url,
            views_raw=v.views_raw,
            views_num=v.views_num,
            published_raw=v.published_raw,
            duration_raw=v.duration_raw
        ) for v in run.videos if v.collected_from == 'search'
    ]
    # "People also watched" usually comes from 'module' or similar. 
    # Logic in collector used 'search' vs 'watch_page' for collected_from 
    # and source_type distinguishes specific source.
    
    people_top = [
        VideoObject(
            source=v.source_type,
            rank=v.rank,
            title=v.title,
            channel_name=v.channel_name,
            video_id=v.video_id,
            video_url=v.video_url,
            views_raw=v.views_raw,
            views_num=v.views_num,
            published_raw=v.published_raw,
            duration_raw=v.duration_raw
        ) for v in run.videos if v.source_type == 'people_also_watched'
    ]
    
    fallback_top = [
        VideoObject(
            source=v.source_type,
            rank=v.rank,
            title=v.title,
            channel_name=v.channel_name,
            video_id=v.video_id,
            video_url=v.video_url,
            views_raw=v.views_raw,
            views_num=v.views_num,
            published_raw=v.published_raw,
            duration_raw=v.duration_raw
        ) for v in run.videos if v.source_type == 'related_fallback'
    ]

    templates = [
        TemplateObject(
            template_text=t.template_text,
            example_1=t.example_1,
            example_2=t.example_2
        ) for t in run.templates
    ]

    return StatusResponse(
        job_id=run.id,
        keyword=run.keyword,
        status=run.status,
        hl=run.hl,
        gl=run.gl,
        search_top=search_top,
        people_also_watched_top=people_top,
        related_fallback_top=fallback_top,
        templates=templates,
        error_message=run.error_message
    )

# --- Ensure we sync async task properly ---
async def run_collection_job(run_id: uuid.UUID, keyword: str):
    await collect_youtube_data(run_id, keyword)

@router.post("/collect/youtube", response_model=CollectResponse)
async def trigger_collection(
    request: CollectRequest, 
    background_tasks: BackgroundTasks, 
    db: Session = Depends(get_db)
):
    # Check cache (same keyword, success, < 24h)
    if not request.force_refresh:
        yesterday = datetime.utcnow() - timedelta(hours=24)
        cached_run = db.query(Run).filter(
            Run.keyword == request.keyword,
            Run.status == "success",
            Run.finished_at >= yesterday
        ).order_by(desc(Run.finished_at)).first()

        if cached_run:
            response_data = format_run_response(cached_run).dict()
            # Pydantic dict() might have UUIDs not strings, but FastAPI handles JSON encoding usually.
            # However, `result` field is Dict[str, Any], so let's ensure it's serializable if needed.
            # We return it as a dict matching StatusResponse shape.
            
            # Need to convert UUIDs to str for the Dict if standard json encoder is picky, 
            # but FastAPI jsonable_encoder handles pydantic models fine.
            return CollectResponse(
                job_id=cached_run.id,
                status="success",
                cached=True,
                result=response_data
            )

    # Create new run
    new_run = Run(keyword=request.keyword, status="queued")
    db.add(new_run)
    db.commit()
    db.refresh(new_run)

    # Dispatch background task
    background_tasks.add_task(run_collection_job, new_run.id, request.keyword)

    return CollectResponse(
        job_id=new_run.id,
        status="queued",
        cached=False
    )

@router.get("/collect/status/{job_id}", response_model=StatusResponse)
def get_status(job_id: uuid.UUID, db: Session = Depends(get_db)):
    run = db.query(Run).filter(Run.id == job_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return format_run_response(run)
