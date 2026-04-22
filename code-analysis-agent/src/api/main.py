import sys
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from sqlmodel import SQLModel

from ..core.config import get_settings
from ..core.database import get_engine
from ..core.logging import setup_logging
from ..schemas import HealthResponse
from ..core.constants import TriggerEventType, TriggerSource, COMMAND_KEYWORDS
from ..services.feishu_mcp import FeishuMCPClient
from ..services.trigger_service import TriggerService
from ..services.feishu_client import FeishuClient
from ..services.scheduler import start_scheduler, stop_scheduler
from .router import analysis_router, config_router, repository_router, git_router, log_router

start_time = time.time()

settings = get_settings()
setup_logging()

feishu_mcp_client = None


async def handle_feishu_message(event: dict):
    logger.info(f"Processing Feishu message: {event}")

    content = event.get("content", {})
    text = content.get("text", "")

    if any(keyword in text for keyword in COMMAND_KEYWORDS):
        logger.info(f"Triggering analysis from Feishu command: {text}")

        try:

            trigger_service = TriggerService()
            await trigger_service.trigger_analysis(
                event_type=TriggerEventType.MANUAL,
                source=TriggerSource.FEISHU,
                params={
                    "branch": settings.git_default_branch,
                    "since": "24 hours ago"
                }
            )
        except Exception as e:
            logger.error(f"Analysis trigger failed: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global feishu_mcp_client

    logger.info("Starting application...")

    engine = get_engine()
    SQLModel.metadata.create_all(engine)
    logger.info("Database initialized")

    if settings.feishu_mcp_enabled:
        if settings.feishu_mcp_tat:
            feishu_mcp_client = FeishuMCPClient(
                base_url=settings.feishu_mcp_base_url,
                tat=settings.feishu_mcp_tat
            )
            logger.info("Feishu MCP client initialized with configured TAT")
        elif settings.feishu_app_id and settings.feishu_app_secret:
            feishu_client = FeishuClient(
                app_id=settings.feishu_app_id,
                app_secret=settings.feishu_app_secret
            )
            try:
                token = await feishu_client.get_access_token()
                feishu_mcp_client = FeishuMCPClient(
                    base_url=settings.feishu_mcp_base_url,
                    tat=token
                )
                logger.info("Feishu MCP client initialized with auto-fetched TAT")
            except Exception as e:
                logger.error(f"Failed to initialize Feishu MCP client: {e}")
        else:
            logger.info("Feishu MCP enabled but missing credentials")
    else:
        logger.info("Feishu MCP disabled")



    if settings.schedule_enabled:
        start_scheduler()
        logger.info("Scheduler started")

    yield

    if feishu_mcp_client:
        await feishu_mcp_client.close()
        logger.info("Feishu MCP client stopped")

    if settings.schedule_enabled:
        stop_scheduler()
        logger.info("Scheduler stopped")

    logger.info("Application shutdown")


app = FastAPI(
    title="Code Analysis Agent",
    description="基于 LangChain 的代码变更分析系统",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    # 调试模式下记录详细请求信息
    if settings.debug:
        logger.debug(f"📨 Incoming request: {request.method} {request.url.path}")
        logger.debug(f"   Query params: {dict(request.query_params)}")
        
        # 记录请求体（如果存在）
        try:
            body = await request.body()
            if body:
                logger.debug(f"   Request body: {body[:200]}")  # 限制长度
                # 重新设置请求体，因为已经被读取了
                async def receive():
                    return {"type": "http.request", "body": body}
                request._receive = receive
        except Exception as e:
            logger.debug(f"   Could not read request body: {e}")
    else:
        logger.info(f"Request: {request.method} {request.url.path}")
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    
    if settings.debug:
        logger.debug(f"📤 Response: {response.status_code} ({process_time:.3f}s)")
    else:
        logger.info(f"Response: {response.status_code}")
    
    # 在响应头中添加处理时间（仅调试模式）
    if settings.debug:
        response.headers["X-Process-Time"] = str(process_time)
    
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    uptime = int(time.time() - start_time)

    checks = {
        "database": "ok",
        "git_repo": "ok",
        "llm": "ok" if settings.openai_api_key else "not_configured",
        "feishu_mcp": "initialized" if feishu_mcp_client else "disabled",
    }

    return HealthResponse(
        status="healthy",
        version="1.0.0",
        uptime=uptime,
        checks=checks,
    )


@app.get("/api/debug/info")
async def debug_info():
    """调试信息端点（仅调试模式可用）"""
    if not settings.debug:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Debug mode is not enabled"
        )
    
    return {
        "debug_mode": True,
        "settings": {
            "app_name": settings.app_name,
            "host": settings.host,
            "port": settings.port,
            "reload": settings.reload,
            "openai_model": settings.openai_model,
            "git_default_branch": settings.git_default_branch,
            "schedule_enabled": settings.schedule_enabled,
            "database_echo": settings.database_echo,
            "feishu_longpoll_enabled": settings.feishu_longpoll_enabled,
            "feishu_mcp_enabled": settings.feishu_mcp_enabled,
        },
        "environment": {
            "python_version": sys.version,
            "platform": sys.platform,
        }
    }

app.include_router(analysis_router, prefix="/api/v1", tags=["analysis"])
app.include_router(config_router, prefix="/api/v1", tags=["config"])
app.include_router(repository_router, prefix="/api/v1", tags=["repository"])
app.include_router(git_router, prefix="/api/v1", tags=["git"])
app.include_router(log_router, prefix="/api/v1", tags=["log"])


@app.post("/api/feishu/mcp/initialize")
async def initialize_mcp(tat: str, allowed_tools: list[str]):
    """初始化 MCP 连接"""
    global feishu_mcp_client
    
    try:
        # 初始化 MCP 客户端（更新全局实例）
        feishu_mcp_client = FeishuMCPClient(tat=tat)
        result = await feishu_mcp_client.initialize(tat, allowed_tools)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/feishu/mcp/tools")
async def list_mcp_tools():
    """列出 MCP 可用工具"""
    if not feishu_mcp_client:
        raise HTTPException(status_code=404, detail="MCP client not initialized")
    
    try:
        result = await feishu_mcp_client.list_tools()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/feishu/mcp/call")
async def call_mcp_tool(tool_name: str, params: dict):
    """调用 MCP 工具"""
    if not feishu_mcp_client:
        raise HTTPException(status_code=404, detail="MCP client not initialized")
    
    try:
        result = await feishu_mcp_client.call_tool(tool_name, params)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    return {
        "name": "Code Analysis Agent",
        "version": "1.0.0",
        "status": "running",
        "feishu_mcp": feishu_mcp_client is not None,
    }
