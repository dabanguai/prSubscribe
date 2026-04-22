import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import APIKeyHeader
from sqlmodel import Session
from loguru import logger

from ...core.config import get_settings
from ...core.database import get_session
from ...services.analysis_service import AnalysisService
from ...models.database import Repository

analysis_router = APIRouter()
api_key_header = APIKeyHeader(name="Authorization", auto_error=False)

async def verify_api_key(api_key: str = Depends(api_key_header)):
    settings = get_settings()
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key"
        )

    token = api_key.replace("Bearer ", "").replace("bearer ", "")
    if token != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )

    return True


def _parse_risks(risks_field) -> list:
    if risks_field is None:
        return []
    if isinstance(risks_field, list):
        return risks_field
    if isinstance(risks_field, str):
        try:
            return json.loads(risks_field)
        except json.JSONDecodeError:
            return []
    return []


@analysis_router.get("/analysis")
async def list_analysis_records(
    filter_status: Optional[str] = Query(None, alias="status", description="Filter by status"),
    branch: Optional[str] = Query(None, description="Filter by branch"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Page size"),
    _: bool = Depends(verify_api_key),
    session: Session = Depends(get_session)
):
    service = AnalysisService()
    offset = (page - 1) * page_size

    records = service.list_records(
        status=filter_status,
        branch=branch,
        limit=page_size,
        offset=offset
    )

    result = []
    for r in records:
        repo_name = None
        if r.repository_id:
            repo = session.get(Repository, r.repository_id)
            repo_name = repo.name if repo else None
        
        branch_display = r.branch
        if r.branch.startswith('pr:') and r.pr_title:
            branch_display = f"PR #{r.branch[3:]} - {r.pr_title}"
        elif r.branch.startswith('pr:'):
            branch_display = f"PR #{r.branch[3:]}"
        
        result.append({
            "id": r.id,
            "repository_id": r.repository_id,
            "repositoryName": repo_name,
            "branch": branch_display,
            "pr_title": r.pr_title,
            "commit_count": r.commit_count,
            "summary": r.summary,
            "risks": _parse_risks(r.risks),
            "document_url": r.document_url,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        })

    return {
        "success": True,
        "data": result,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": len(records)
        }
    }


@analysis_router.get("/analysis/{analysis_id}")
async def get_analysis_record(
    analysis_id: str,
    _: bool = Depends(verify_api_key),
    session: Session = Depends(get_session)
):
    service = AnalysisService()
    record = service.get_record(analysis_id)

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis record not found"
        )

    repo_name = None
    if record.repository_id:
        repo = session.get(Repository, record.repository_id)
        repo_name = repo.name if repo else None

    return {
        "success": True,
        "data": {
            "id": record.id,
            "repository_id": record.repository_id,
            "repositoryName": repo_name,
            "branch": record.branch,
            "since": record.since.isoformat() if record.since else None,
            "until": record.until.isoformat() if record.until else None,
            "commit_count": record.commit_count,
            "summary": record.summary,
            "risks": _parse_risks(record.risks),
            "document_url": record.document_url,
            "status": record.status,
            "error_message": record.error_message,
            "created_at": record.created_at.isoformat() if record.created_at else None,
            "updated_at": record.updated_at.isoformat() if record.updated_at else None,
        }
    }
