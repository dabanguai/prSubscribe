from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class SyncStatus(str, Enum):
    NOT_SYNCED = "not_synced"
    SYNCING = "syncing"
    SYNCED = "synced"
    FAILED = "failed"


class RepositoryBase(BaseModel):
    """仓库基础模型"""
    name: str = Field(..., max_length=100, description="仓库名称")
    url: str = Field(..., max_length=512, description="仓库URL")
    description: Optional[str] = Field(None, description="仓库描述")
    default_branch: str = Field(default="main", description="默认分支")
    is_active: bool = Field(default=True, description="是否启用")


class RepositoryCreate(RepositoryBase):
    """创建仓库"""
    pass


class RepositoryUpdate(BaseModel):
    """更新仓库"""
    name: Optional[str] = Field(None, max_length=100)
    url: Optional[str] = Field(None, max_length=512)
    description: Optional[str] = None
    default_branch: Optional[str] = None
    is_active: Optional[bool] = None


class RepositoryResponse(RepositoryBase):
    """仓库响应模型"""
    id: str
    local_path: Optional[str]
    sync_status: SyncStatus
    last_sync_at: Optional[datetime]
    last_analysis_at: Optional[datetime]
    sync_error: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class PullRequestResponse(BaseModel):
    """PR响应模型"""
    id: str
    repository_id: str
    number: int
    title: str
    body: Optional[str]
    state: str
    user_login: str
    user_name: Optional[str]
    user_avatar_url: Optional[str]
    created_at_gitee: datetime
    updated_at_gitee: datetime
    merged_at: Optional[datetime]
    head_ref: str
    head_sha: str
    base_ref: str
    base_sha: str
    html_url: str
    mergeable: bool
    merged: bool
    is_deleted: bool
    last_sync_at: datetime
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class BranchResponse(BaseModel):
    """分支响应模型"""
    id: str
    repository_id: str
    name: str
    commit_sha: str
    commit_message: Optional[str]
    commit_author: Optional[str]
    commit_date: Optional[datetime]
    is_protected: bool
    is_default: bool
    is_deleted: bool
    last_sync_at: datetime
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
