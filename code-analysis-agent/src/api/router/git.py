from fastapi import APIRouter, HTTPException, Depends, Query
from sqlmodel import Session, select
from typing import List, Optional

from ...core.database import get_session
from ...core.config import get_settings
from ...services.git_service import GitService
from ...services.repository_service import RepositoryService
from ...services.sync_service import SyncService
from ...models.database import ConfigItem

git_router = APIRouter()
settings = get_settings()


def get_config_from_db(session: Session, name: str = "feishu_config") -> Optional[dict]:
    """从数据库获取配置"""
    statement = select(ConfigItem).where(ConfigItem.name == name)
    config = session.exec(statement).first()
    if config:
        return config.config
    return None


def get_git_service(session: Session = Depends(get_session)) -> GitService:
    """获取Git服务实例，优先从数据库读取配置"""
    db_config = get_config_from_db(session)
    gitee_token = None
    
    if db_config:
        gitee_token = db_config.get("gitee_token")
    
    if not gitee_token:
        gitee_token = getattr(settings, 'gitee_token', None)
    
    return GitService(gitee_token=gitee_token)


def get_sync_service(
    session: Session = Depends(get_session),
    git_service: GitService = Depends(get_git_service)
) -> SyncService:
    """获取同步服务实例"""
    return SyncService(session, git_service)


@git_router.post("/repositories/{repo_id}/sync/pulls")
async def sync_repository_pulls(
    repo_id: str,
    state: str = Query("open", description="PR状态: open, closed, all"),
    force: bool = Query(False, description="强制同步，忽略缓存"),
    sync_service: SyncService = Depends(get_sync_service)
):
    """同步仓库PR数据到数据库"""
    try:
        result = await sync_service.sync_pull_requests(repo_id, state, force)
        return {
            "success": True,
            "data": result
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"同步PR失败: {str(e)}")


@git_router.post("/repositories/{repo_id}/sync/branches")
async def sync_repository_branches(
    repo_id: str,
    force: bool = Query(False, description="强制同步，忽略缓存"),
    sync_service: SyncService = Depends(get_sync_service)
):
    """同步仓库分支数据到数据库"""
    try:
        result = await sync_service.sync_branches(repo_id, force)
        return {
            "success": True,
            "data": result
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"同步分支失败: {str(e)}")


@git_router.get("/repositories/{repo_id}/branches")
async def get_repository_branches(
    repo_id: str,
    use_cache: bool = Query(True, description="是否使用缓存数据"),
    include_deleted: bool = Query(False, description="是否包含已删除的分支"),
    session: Session = Depends(get_session),
    git_service: GitService = Depends(get_git_service),
    sync_service: SyncService = Depends(get_sync_service)
):
    """获取仓库分支列表（优先从数据库读取）"""
    repo_service = RepositoryService(session)
    repository = repo_service.get_repository(repo_id)
    
    if not repository:
        raise HTTPException(status_code=404, detail="仓库不存在")
    
    if use_cache:
        result = sync_service.get_branches(repo_id, include_deleted)
        if result["total"] > 0:
            return result
    
    try:
        owner, repo = git_service.parse_repo_url(repository.url)
        branches = await git_service.get_gitee_branches(owner, repo)
        
        for branch in branches:
            if branch["name"] == repository.default_branch:
                branch["is_default"] = True
            else:
                branch["is_default"] = False
        
        return {
            "data": branches,
            "total": len(branches)
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取分支失败: {str(e)}")


@git_router.get("/repositories/{repo_id}/info")
async def get_repository_info(
    repo_id: str,
    session: Session = Depends(get_session),
    git_service: GitService = Depends(get_git_service)
):
    """获取仓库详细信息"""
    repo_service = RepositoryService(session)
    repository = repo_service.get_repository(repo_id)
    
    if not repository:
        raise HTTPException(status_code=404, detail="仓库不存在")
    
    try:
        owner, repo = git_service.parse_repo_url(repository.url)
        repo_info = await git_service.get_gitee_repo_info(owner, repo)
        return repo_info
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取仓库信息失败: {str(e)}")


@git_router.get("/repositories/{repo_id}/commits")
async def get_repository_commits(
    repo_id: str,
    branch: str = None,
    page: int = 1,
    per_page: int = 20,
    session: Session = Depends(get_session),
    git_service: GitService = Depends(get_git_service)
):
    """获取仓库提交历史"""
    repo_service = RepositoryService(session)
    repository = repo_service.get_repository(repo_id)
    
    if not repository:
        raise HTTPException(status_code=404, detail="仓库不存在")
    
    try:
        owner, repo = git_service.parse_repo_url(repository.url)
        result = await git_service.get_gitee_commits(
            owner, repo, 
            branch=branch or repository.default_branch,
            page=page,
            per_page=per_page
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取提交历史失败: {str(e)}")


@git_router.post("/repositories/{repo_id}/analyze")
async def analyze_repository_branch(
    repo_id: str,
    request_body: dict,
    session: Session = Depends(get_session)
):
    """触发仓库分支分析（API优先，Git fallback）"""
    import os
    from ...services.analysis_service import AnalysisService
    from ...schemas.repository import SyncStatus
    
    branch = request_body.get("branch")
    since = request_body.get("since", "24 hours ago")
    
    if not branch:
        raise HTTPException(status_code=400, detail="branch is required")
    
    repo_service = RepositoryService(session)
    repository = repo_service.get_repository(repo_id)
    
    if not repository:
        raise HTTPException(status_code=404, detail="仓库不存在")
    
    local_path_exists = repository.local_path and os.path.exists(repository.local_path)
    
    if not repository.url and not local_path_exists:
        raise HTTPException(
            status_code=400,
            detail="仓库URL和本地路径均不可用，无法执行分析"
        )
    
    try:
        analysis_service = AnalysisService(
            repo_path=repository.local_path if local_path_exists else None,
            repository_id=repo_id,
            repo_url=repository.url
        )
        result = await analysis_service.analyze({
            "branch": branch,
            "since": since
        })
        
        repo_service.update_last_analysis_time(repo_id)
        
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@git_router.get("/repositories/{repo_id}/pulls")
async def get_repository_pulls(
    repo_id: str,
    state: str = "open",
    page: int = 1,
    per_page: int = 20,
    use_cache: bool = Query(True, description="是否使用缓存数据"),
    include_deleted: bool = Query(False, description="是否包含已删除的PR"),
    session: Session = Depends(get_session),
    git_service: GitService = Depends(get_git_service),
    sync_service: SyncService = Depends(get_sync_service)
):
    """获取仓库PR列表（优先从数据库读取）"""
    repo_service = RepositoryService(session)
    repository = repo_service.get_repository(repo_id)
    
    if not repository:
        raise HTTPException(status_code=404, detail="仓库不存在")
    
    if use_cache:
        result = sync_service.get_pull_requests(repo_id, state, page, per_page, include_deleted)
        if result["total"] > 0:
            return result
    
    try:
        owner, repo = git_service.parse_repo_url(repository.url)
        result = await git_service.get_gitee_pull_requests(
            owner, repo,
            state=state,
            page=page,
            per_page=per_page
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取PR列表失败: {str(e)}")


@git_router.post("/repositories/{repo_id}/pulls/get")
async def get_repository_pull(
    repo_id: str,
    request_body: dict,
    use_cache: bool = Query(True, description="是否使用缓存数据"),
    session: Session = Depends(get_session),
    git_service: GitService = Depends(get_git_service),
    sync_service: SyncService = Depends(get_sync_service)
):
    """获取单个PR详情（优先从数据库读取）"""
    pr_number = request_body.get("pr_number")
    if not pr_number:
        raise HTTPException(status_code=400, detail="pr_number is required")
    
    repo_service = RepositoryService(session)
    repository = repo_service.get_repository(repo_id)
    
    if not repository:
        raise HTTPException(status_code=404, detail="仓库不存在")
    
    if use_cache:
        pr = sync_service.get_pull_request(repo_id, pr_number)
        if pr:
            return pr
    
    try:
        owner, repo = git_service.parse_repo_url(repository.url)
        pr = await git_service.get_gitee_pull_request(owner, repo, pr_number)
        return pr
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取PR详情失败: {str(e)}")


@git_router.post("/repositories/{repo_id}/pulls/delete")
async def delete_repository_pull(
    repo_id: str,
    request_body: dict,
    sync_service: SyncService = Depends(get_sync_service)
):
    """标记PR为已删除"""
    pr_number = request_body.get("pr_number")
    if not pr_number:
        raise HTTPException(status_code=400, detail="pr_number is required")
    
    try:
        success = sync_service.mark_pr_deleted(repo_id, pr_number)
        if success:
            return {"success": True, "message": "PR已标记为删除"}
        else:
            raise HTTPException(status_code=404, detail="PR不存在")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除PR失败: {str(e)}")


@git_router.post("/repositories/{repo_id}/branches/delete")
async def delete_repository_branch(
    repo_id: str,
    request_body: dict,
    sync_service: SyncService = Depends(get_sync_service)
):
    """标记分支为已删除"""
    branch_name = request_body.get("branch_name")
    if not branch_name:
        raise HTTPException(status_code=400, detail="branch_name is required")
    
    try:
        success = sync_service.mark_branch_deleted(repo_id, branch_name)
        if success:
            return {"success": True, "message": "分支已标记为删除"}
        else:
            raise HTTPException(status_code=404, detail="分支不存在")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除分支失败: {str(e)}")


@git_router.post("/repositories/{repo_id}/analyze-commit")
async def analyze_repository_commit(
    repo_id: str,
    request_body: dict,
    session: Session = Depends(get_session)
):
    """分析单个提交（API优先，Git fallback）"""
    import os
    from ...services.analysis_service import AnalysisService
    from ...schemas.repository import SyncStatus
    
    commit_hash = request_body.get("commit_hash")
    if not commit_hash:
        raise HTTPException(status_code=400, detail="commit_hash is required")
    
    repo_service = RepositoryService(session)
    repository = repo_service.get_repository(repo_id)
    
    if not repository:
        raise HTTPException(status_code=404, detail="仓库不存在")
    
    local_path_exists = repository.local_path and os.path.exists(repository.local_path)
    
    if not repository.url and not local_path_exists:
        raise HTTPException(
            status_code=400,
            detail="仓库URL和本地路径均不可用，无法执行分析"
        )
    
    try:
        analysis_service = AnalysisService(
            repo_path=repository.local_path if local_path_exists else None,
            repository_id=repo_id,
            repo_url=repository.url
        )
        result = await analysis_service.analyze_commit({
            "commit_hash": commit_hash
        })
        
        repo_service.update_last_analysis_time(repo_id)
        
        return {
            "success": True,
            "data": result
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@git_router.post("/repositories/{repo_id}/analyze-pr")
async def analyze_repository_pr(
    repo_id: str,
    request_body: dict,
    session: Session = Depends(get_session),
    git_service: GitService = Depends(get_git_service)
):
    """分析PR（API优先，Git fallback）"""
    import os
    from ...services.analysis_service import AnalysisService
    from ...schemas.repository import SyncStatus
    
    pr_number = request_body.get("pr_number")
    if not pr_number:
        raise HTTPException(status_code=400, detail="pr_number is required")
    
    repo_service = RepositoryService(session)
    repository = repo_service.get_repository(repo_id)
    
    if not repository:
        raise HTTPException(status_code=404, detail="仓库不存在")
    
    local_path_exists = repository.local_path and os.path.exists(repository.local_path)
    
    if not repository.url and not local_path_exists:
        raise HTTPException(
            status_code=400,
            detail="仓库URL和本地路径均不可用，无法执行分析"
        )
    
    try:
        owner, repo = git_service.parse_repo_url(repository.url)
        pr_info = await git_service.get_gitee_pull_request(owner, repo, pr_number)
        
        analysis_service = AnalysisService(
            repo_path=repository.local_path if local_path_exists else None,
            repository_id=repo_id,
            repo_url=repository.url
        )
        result = await analysis_service.analyze_pr({
            "pr_number": pr_number,
            "base_sha": pr_info["base"]["sha"],
            "head_sha": pr_info["head"]["sha"],
            "pr_title": pr_info["title"]
        })
        
        repo_service.update_last_analysis_time(repo_id)
        
        return {
            "success": True,
            "data": result
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")
