from contextlib import asynccontextmanager
from pathlib import Path
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, SessionLocal, Base
from app.services.seed import seed_tools

# 라우터
from app.routers import auth, tools, admin, storage


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 시작 시 테이블 생성 + 시드 데이터
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_tools(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="사무 자동화 플랫폼",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 공통 라우터
app.include_router(auth.router)
app.include_router(tools.router)
app.include_router(admin.router)
app.include_router(storage.router)

# 서비스별 라우터 (패키지명 충돌 방지: 폴더명 "interior")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "service-interior"))
from interior.router import router as interior_router
app.include_router(interior_router, prefix="/api/tools/interior")


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
