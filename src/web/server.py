"""
Web server for emr-contradiction-accumulator
FastAPI Web 服务
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uuid
import os
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

# 定义项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent

from src.core.accumulator import create_accumulator
from src.storage import create_report_store
from src.utils import setup_logger

setup_logger()

# 创建应用
app = FastAPI(
    title="EMR Contradiction Accumulator API",
    description="病历矛盾累积器 API 服务",
    version="0.1.0"
)

# 初始化累积器和存储
accumulator = create_accumulator()
report_store = create_report_store()
templates = Jinja2Templates(directory=str(PROJECT_ROOT / "templates"))


# 模型定义
class AnalyzeRequest(BaseModel):
    """分析请求"""
    patient_id: str
    documents: List[Dict[str, Any]]
    options: Optional[Dict[str, Any]] = None


class AnalyzeResponse(BaseModel):
    """分析响应"""
    success: bool
    patient_id: str
    report_id: str
    contradiction_count: int
    risk_score: float
    message: Optional[str] = None


class AnalyzeBatchRequest(BaseModel):
    """批量分析请求"""
    patients: List[Dict[str, Any]]


class ReportResponse(BaseModel):
    """报告响应"""
    success: bool
    report: Dict[str, Any]


# API 路由
@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "service": "emr-contradiction-accumulator"}


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze_single(request: AnalyzeRequest):
    """单患者分析"""
    try:
        # 构造数据
        data = {
            "patient_id": request.patient_id,
            "documents": request.documents
        }

        # 创建临时文件
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            import json
            json.dump(data, f, ensure_ascii=False)
            temp_file = f.name

        try:
            # 分析
            report = accumulator.analyze_file(temp_file)

            # 存储报告
            report_id = str(uuid.uuid4())
            report_store.save_report(report_id, report)

            return AnalyzeResponse(
                success=True,
                patient_id=request.patient_id,
                report_id=report_id,
                contradiction_count=report.contradiction_count,
                risk_score=report.risk_score
            )

        finally:
            os.unlink(temp_file)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze-batch")
async def analyze_batch(request: AnalyzeBatchRequest, background_tasks: BackgroundTasks):
    """批量分析"""
    try:
        all_reports = []

        for patient in request.patients:
            # 构造数据
            data = {
                "patient_id": patient.get("patient_id"),
                "documents": patient.get("documents", [])
            }

            # 创建临时文件
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                import json
                json.dump(data, f, ensure_ascii=False)
                temp_file = f.name

            try:
                report = accumulator.analyze_file(temp_file)
                all_reports.append(report)
            finally:
                os.unlink(temp_file)

        # 累积结果
        combined_report = accumulator.accumulate_contradictions(all_reports)

        # 生成响应
        summary = accumulator.generate_report(combined_report, output_format='json')

        return {
            "success": True,
            "patient_count": len(request.patients),
            "total_contradictions": summary.get("contradiction_count", 0),
            "risk_score": summary.get("risk_score", 0),
            "report": summary
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/report/{report_id}", response_model=ReportResponse)
async def get_report(report_id: str):
    """获取报告"""
    report = report_store.get_report(report_id)

    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    return ReportResponse(success=True, report=report)


@app.get("/reports")
async def list_reports(limit: int = 10, offset: int = 0):
    """列出所有报告"""
    reports = report_store.list_reports()
    total = len(reports)

    return {
        "success": True,
        "total": total,
        "limit": limit,
        "offset": offset,
        "reports": reports[offset:offset + limit]
    }


# 静态文件和模板 - 指向项目根目录的 static 目录
app.mount("/static", StaticFiles(directory=str(PROJECT_ROOT / "static")), name="static")


@app.get("/", include_in_schema=False)
async def index(request):
    """首页"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/detail/{report_id}", include_in_schema=False)
async def detail(request, report_id: str):
    """详情页"""
    return templates.TemplateResponse("detail.html", {"request": request, "report_id": report_id})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
