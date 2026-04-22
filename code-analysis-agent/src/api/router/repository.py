from fastapi import APIRouter, HTTPException, Depends
from sqlmodel import Session
from typing import List
from loguru import logger

from ...core.database import get_session
from ...services.repository_service import RepositoryService
from ...schemas.repository import RepositoryCreate, RepositoryUpdate, RepositoryResponse

repository_router = APIRouter()


def get_repository_service(session: Session = Depends(get_session)) -> RepositoryService:
    """获取仓库服务实例"""
    return RepositoryService(session)


@repository_router.get("/repositories", response_model=List[RepositoryResponse])
async def get_repositories(
    is_active: bool = None,
    service: RepositoryService = Depends(get_repository_service)
):
    """获取仓库列表"""
    try:
        logger.info(f"Getting repositories, is_active={is_active}")
        result = service.get_repositories(is_active)
        logger.info(f"Found {len(result)} repositories")
        return result
    except Exception as e:
        logger.error(f"Failed to get repositories: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"获取仓库列表失败: {str(e)}")


@repository_router.post("/repositories", response_model=RepositoryResponse)
async def create_repository(
    repository_data: RepositoryCreate,
    service: RepositoryService = Depends(get_repository_service)
):
    """创建仓库"""
    try:
        return service.create_repository(repository_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@repository_router.get("/repositories/{repo_id}", response_model=RepositoryResponse)
async def get_repository(
    repo_id: str,
    service: RepositoryService = Depends(get_repository_service)
):
    """获取仓库详情"""
    repository = service.get_repository(repo_id)
    if not repository:
        raise HTTPException(status_code=404, detail="仓库不存在")
    return repository


@repository_router.put("/repositories/{repo_id}", response_model=RepositoryResponse)
async def update_repository(
    repo_id: str,
    repository_data: RepositoryUpdate,
    service: RepositoryService = Depends(get_repository_service)
):
    """更新仓库"""
    try:
        return service.update_repository(repo_id, repository_data)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@repository_router.delete("/repositories/{repo_id}")
async def delete_repository(
    repo_id: str,
    service: RepositoryService = Depends(get_repository_service)
):
    """删除仓库"""
    try:
        service.delete_repository(repo_id)
        return {"message": "仓库已删除"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@repository_router.post("/repositories/{repo_id}/sync")
async def sync_repository(
    repo_id: str,
    service: RepositoryService = Depends(get_repository_service)
):
    """同步仓库"""
    try:
        result = service.sync_repository(repo_id)
        return {
            "id": repo_id,
            "sync_status": "syncing",
            "message": result["message"]
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"仓库同步失败: {str(e)}")


@repository_router.get("/repositories/{repo_id}/analyses")
async def get_repository_analyses(
    repo_id: str,
    page: int = 1,
    page_size: int = 20,
    service: RepositoryService = Depends(get_repository_service)
):
    """获取仓库分析记录"""
    try:
        return service.get_repository_analyses(repo_id, page, page_size)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
