from typing import List, Optional
from datetime import datetime
from sqlmodel import Session, select
import uuid
from loguru import logger

from ..models.database import PullRequest, Branch, Repository
from ..services.git_service import GitService


class SyncService:
    """PR和分支同步服务"""
    
    def __init__(self, session: Session, git_service: GitService):
        self.session = session
        self.git_service = git_service
        self.logger = logger.bind(name="sync")
    
    async def sync_pull_requests(
        self, 
        repository_id: str, 
        state: str = "open",
        force: bool = False
    ) -> dict:
        """同步仓库的PR数据"""
        repository = self.session.get(Repository, repository_id)
        if not repository:
            raise ValueError("仓库不存在")
        
        owner, repo = self.git_service.parse_repo_url(repository.url)
        
        page = 1
        per_page = 100
        total_synced = 0
        total_updated = 0
        total_new = 0
        
        while True:
            try:
                result = await self.git_service.get_gitee_pull_requests(
                    owner, repo, state=state, page=page, per_page=per_page
                )
                
                if not result.get("data"):
                    break
                
                for pr_data in result["data"]:
                    synced, is_new = await self._sync_single_pr(repository_id, pr_data)
                    total_synced += 1
                    if is_new:
                        total_new += 1
                    elif synced:
                        total_updated += 1
                
                if len(result["data"]) < per_page:
                    break
                
                page += 1
                
            except Exception as e:
                self.logger.error(f"Failed to sync PRs page {page}: {e}")
                break
        
        self.session.commit()
        
        return {
            "total_synced": total_synced,
            "total_new": total_new,
            "total_updated": total_updated,
            "message": f"成功同步 {total_synced} 个PR（新增 {total_new}，更新 {total_updated}）"
        }
    
    async def _sync_single_pr(self, repository_id: str, pr_data: dict) -> tuple:
        """同步单个PR"""
        pr_number = pr_data.get("number")
        
        existing_pr = self.session.exec(
            select(PullRequest).where(
                PullRequest.repository_id == repository_id,
                PullRequest.number == pr_number
            )
        ).first()
        
        created_at_gitee = self._parse_datetime(pr_data.get("created_at"))
        updated_at_gitee = self._parse_datetime(pr_data.get("updated_at"))
        merged_at = self._parse_datetime(pr_data.get("merged_at"))
        
        if existing_pr:
            existing_pr.title = pr_data.get("title", "")
            existing_pr.body = pr_data.get("body", "")
            existing_pr.state = pr_data.get("state", "")
            existing_pr.user_login = pr_data.get("user", {}).get("login", "")
            existing_pr.user_name = pr_data.get("user", {}).get("name")
            existing_pr.user_avatar_url = pr_data.get("user", {}).get("avatar_url")
            existing_pr.updated_at_gitee = updated_at_gitee
            existing_pr.merged_at = merged_at
            existing_pr.head_ref = pr_data.get("head", {}).get("ref", "")
            existing_pr.head_sha = pr_data.get("head", {}).get("sha", "")
            existing_pr.base_ref = pr_data.get("base", {}).get("ref", "")
            existing_pr.base_sha = pr_data.get("base", {}).get("sha", "")
            existing_pr.mergeable = pr_data.get("mergeable", False)
            existing_pr.merged = pr_data.get("merged", False)
            existing_pr.last_sync_at = datetime.now()
            existing_pr.updated_at = datetime.now()
            
            return True, False
        else:
            new_pr = PullRequest(
                id=str(uuid.uuid4()),
                repository_id=repository_id,
                number=pr_number,
                title=pr_data.get("title", ""),
                body=pr_data.get("body", ""),
                state=pr_data.get("state", ""),
                user_login=pr_data.get("user", {}).get("login", ""),
                user_name=pr_data.get("user", {}).get("name"),
                user_avatar_url=pr_data.get("user", {}).get("avatar_url"),
                created_at_gitee=created_at_gitee,
                updated_at_gitee=updated_at_gitee,
                merged_at=merged_at,
                head_ref=pr_data.get("head", {}).get("ref", ""),
                head_sha=pr_data.get("head", {}).get("sha", ""),
                base_ref=pr_data.get("base", {}).get("ref", ""),
                base_sha=pr_data.get("base", {}).get("sha", ""),
                html_url=pr_data.get("html_url", ""),
                mergeable=pr_data.get("mergeable", False),
                merged=pr_data.get("merged", False),
                last_sync_at=datetime.now()
            )
            self.session.add(new_pr)
            
            return True, True
        
        return False, False
    
    async def sync_branches(self, repository_id: str, force: bool = False) -> dict:
        """同步仓库的分支数据"""
        repository = self.session.get(Repository, repository_id)
        if not repository:
            raise ValueError("仓库不存在")
        
        owner, repo = self.git_service.parse_repo_url(repository.url)
        
        try:
            branches_data = await self.git_service.get_gitee_branches(owner, repo)
            
            total_synced = 0
            total_updated = 0
            total_new = 0
            
            for branch_data in branches_data:
                synced, is_new = await self._sync_single_branch(
                    repository_id, 
                    branch_data, 
                    repository.default_branch
                )
                total_synced += 1
                if is_new:
                    total_new += 1
                elif synced:
                    total_updated += 1
            
            self.session.commit()
            
            return {
                "total_synced": total_synced,
                "total_new": total_new,
                "total_updated": total_updated,
                "message": f"成功同步 {total_synced} 个分支（新增 {total_new}，更新 {total_updated}）"
            }
            
        except Exception as e:
            self.logger.error(f"Failed to sync branches: {e}")
            raise
    
    async def _sync_single_branch(
        self, 
        repository_id: str, 
        branch_data: dict, 
        default_branch: str
    ) -> tuple:
        """同步单个分支"""
        branch_name = branch_data.get("name")
        
        existing_branch = self.session.exec(
            select(Branch).where(
                Branch.repository_id == repository_id,
                Branch.name == branch_name
            )
        ).first()
        
        commit_date = self._parse_datetime(branch_data.get("commit_date"))
        
        if existing_branch:
            existing_branch.commit_sha = branch_data.get("commit_sha", "")
            existing_branch.commit_message = branch_data.get("commit_message", "")
            existing_branch.commit_author = branch_data.get("commit_author", "")
            existing_branch.commit_date = commit_date
            existing_branch.is_protected = branch_data.get("is_protected", False)
            existing_branch.is_default = (branch_name == default_branch)
            existing_branch.is_deleted = False
            existing_branch.last_sync_at = datetime.now()
            existing_branch.updated_at = datetime.now()
            
            return True, False
        else:
            new_branch = Branch(
                id=str(uuid.uuid4()),
                repository_id=repository_id,
                name=branch_name,
                commit_sha=branch_data.get("commit_sha", ""),
                commit_message=branch_data.get("commit_message", ""),
                commit_author=branch_data.get("commit_author", ""),
                commit_date=commit_date,
                is_protected=branch_data.get("is_protected", False),
                is_default=(branch_name == default_branch),
                last_sync_at=datetime.now()
            )
            self.session.add(new_branch)
            
            return True, True
        
        return False, False
    
    def get_pull_requests(
        self,
        repository_id: str,
        state: str = "open",
        page: int = 1,
        per_page: int = 20,
        include_deleted: bool = False
    ) -> dict:
        """从数据库获取PR列表"""
        query = select(PullRequest).where(
            PullRequest.repository_id == repository_id
        )
        
        if state != "all":
            query = query.where(PullRequest.state == state)
        
        if not include_deleted:
            query = query.where(PullRequest.is_deleted == False)
        
        query = query.order_by(PullRequest.updated_at_gitee.desc())
        
        offset = (page - 1) * per_page
        prs = self.session.exec(query.offset(offset).limit(per_page)).all()
        
        count_query = select(PullRequest).where(
            PullRequest.repository_id == repository_id
        )
        if state != "all":
            count_query = count_query.where(PullRequest.state == state)
        if not include_deleted:
            count_query = count_query.where(PullRequest.is_deleted == False)
        
        total = len(self.session.exec(count_query).all())
        
        return {
            "data": prs,
            "page": page,
            "per_page": per_page,
            "total": total
        }
    
    def get_pull_request(self, repository_id: str, pr_number: int) -> Optional[PullRequest]:
        """从数据库获取单个PR"""
        return self.session.exec(
            select(PullRequest).where(
                PullRequest.repository_id == repository_id,
                PullRequest.number == pr_number
            )
        ).first()
    
    def get_branches(
        self,
        repository_id: str,
        include_deleted: bool = False
    ) -> dict:
        """从数据库获取分支列表"""
        query = select(Branch).where(
            Branch.repository_id == repository_id
        )
        
        if not include_deleted:
            query = query.where(Branch.is_deleted == False)
        
        query = query.order_by(Branch.name)
        
        branches = self.session.exec(query).all()
        
        return {
            "data": branches,
            "total": len(branches)
        }
    
    def mark_pr_deleted(self, repository_id: str, pr_number: int) -> bool:
        """标记PR为已删除"""
        pr = self.get_pull_request(repository_id, pr_number)
        if pr:
            pr.is_deleted = True
            pr.updated_at = datetime.now()
            self.session.commit()
            return True
        return False
    
    def mark_branch_deleted(self, repository_id: str, branch_name: str) -> bool:
        """标记分支为已删除"""
        branch = self.session.exec(
            select(Branch).where(
                Branch.repository_id == repository_id,
                Branch.name == branch_name
            )
        ).first()
        
        if branch:
            branch.is_deleted = True
            branch.updated_at = datetime.now()
            self.session.commit()
            return True
        return False
    
    def _parse_datetime(self, datetime_str: Optional[str]) -> Optional[datetime]:
        """解析日期时间字符串"""
        if not datetime_str:
            return None
        
        try:
            from dateutil import parser
            return parser.parse(datetime_str)
        except Exception as e:
            self.logger.warning(f"Failed to parse datetime {datetime_str}: {e}")
            return None
