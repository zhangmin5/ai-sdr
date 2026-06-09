import time
import traceback

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import engine, Base
from app.routers import leads, campaigns, outreach, followups, meetings, analytics, ab_tests, templates
from app.routers import crm, tracking, automations
from app.routers import landing_pages, teams, webhooks
from app.routers import channels, channels_feishu, channels_wecom
from app.routers import auth
from app.routers import scheduler as scheduler_router
from app.websocket import manager as ws_manager

# Swagger tag metadata
tags_metadata = [
    {"name": "leads", "description": "潜在客户管理 - 创建、查询、评分、导入"},
    {"name": "campaigns", "description": "营销活动管理 - 创建、启动、暂停、完成"},
    {"name": "outreach", "description": "触达管理 - 发送消息、生成内容、批量操作、统计"},
    {"name": "followups", "description": "跟进序列 - 创建多步骤跟进流程"},
    {"name": "meetings", "description": "会议管理 - 预约、更新、取消会议"},
    {"name": "analytics", "description": "数据分析 - 仪表盘、漏斗、事件追踪"},
    {"name": "ab_tests", "description": "A/B测试 - 创建、运行、分析外呼消息测试"},
    {"name": "templates", "description": "消息模板 - 创建、管理、渲染消息模板"},
    {"name": "auth", "description": "认证与用户管理 - 注册、登录、API密钥"},
    {"name": "scheduler", "description": "任务调度 - 后台任务管理、定时发送、每日报告"},
]


def create_app(test_engine=None) -> FastAPI:
    app = FastAPI(
        title=f"{settings.APP_NAME} - AI销售开发代表平台",
        description=(
            "SalesForge AI 是一个智能销售开发代表(SDR)平台，"
            "帮助企业通过AI自动化提升销售触达效率。\n\n"
            "## 核心功能\n"
            "- **潜在客户管理**: 创建、导入、评分、筛选\n"
            "- **营销活动**: 多渠道(邮件/飞书/微信)触达活动\n"
            "- **AI消息生成**: 自动生成个性化销售消息\n"
            "- **跟进序列**: 多步骤自动化跟进\n"
            "- **会议管理**: 在线预约与跟踪\n"
            "- **数据分析**: 销售漏斗、仪表盘、事件追踪\n"
        ),
        version=settings.APP_VERSION,
        openapi_tags=tags_metadata,
        contact={"name": "SalesForge AI Team"},
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Timing middleware
    @app.middleware("http")
    async def add_process_time_header(request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(round(process_time * 1000, 2))
        return response

    # Generic exception handler
    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "error": str(exc),
                "path": str(request.url),
            },
        )

    # Create tables
    _engine = test_engine or engine
    Base.metadata.create_all(bind=_engine)

    # Register routers
    app.include_router(leads.router, prefix="/api/leads", tags=["leads"])
    app.include_router(campaigns.router, prefix="/api/campaigns", tags=["campaigns"])
    app.include_router(outreach.router, prefix="/api/outreach", tags=["outreach"])
    app.include_router(followups.router, prefix="/api/followups", tags=["followups"])
    app.include_router(meetings.router, prefix="/api/meetings", tags=["meetings"])
    app.include_router(analytics.router, prefix="/api/analytics", tags=["analytics"])
    app.include_router(ab_tests.router, prefix="/api/ab-tests", tags=["ab_tests"])
    app.include_router(templates.router, prefix="/api/templates", tags=["templates"])
    app.include_router(crm.router, prefix="/api/integrations/crm", tags=["integrations"])
    app.include_router(tracking.router, prefix="/api/t", tags=["tracking"])
    app.include_router(automations.router, prefix="/api/automations", tags=["automations"])
    app.include_router(landing_pages.router, prefix="/api/landing-pages", tags=["landing_pages"])
    app.include_router(teams.router, prefix="/api/teams", tags=["teams"])
    app.include_router(webhooks.router, prefix="/api/webhooks", tags=["webhooks"])
    app.include_router(channels.router, prefix="/api/channels", tags=["channels"])
    app.include_router(channels_feishu.router, prefix="/api/channels/feishu", tags=["channels"])
    app.include_router(channels_wecom.router, prefix="/api/channels/wecom", tags=["channels"])
    app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
    app.include_router(scheduler_router.router, prefix="/api/scheduler", tags=["scheduler"])

    @app.get("/health")
    def health_check():
        return {
            "status": "ok",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
        }

    # WebSocket endpoint for real-time notifications
    from fastapi import WebSocket, WebSocketDisconnect

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        await ws_manager.connect(websocket)
        try:
            while True:
                # Keep connection alive; client messages are ignored
                await websocket.receive_text()
        except WebSocketDisconnect:
            ws_manager.disconnect(websocket)

    # Seed data (only for production, not test)
    if test_engine is None:
        from app.seed import seed_data, seed_new_features
        seed_data(engine)
        seed_new_features(engine)

    return app


app = create_app()
