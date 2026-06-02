import os
import uuid
import tempfile
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, EmailStr

from .services.pipeline_service import LiveReviewPipeline
from .services.order_service import OrderService
from .config import settings

app = FastAPI(title="直播复盘系统 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pipeline = LiveReviewPipeline()
order_service = OrderService()

processing_tasks: Dict[str, Dict[str, Any]] = {}


class ProcessLiveRequest(BaseModel):
    live_topic: str
    email_recipients: Optional[List[EmailStr]] = None


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    progress: int
    message: str
    result: Optional[Dict[str, Any]] = None


class OrderDataRequest(BaseModel):
    order_data: List[Dict[str, Any]]


@app.get("/")
async def root():
    return {"message": "直播复盘系统 API 运行中", "version": "1.0.0"}


@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/api/process", response_model=Dict[str, Any])
async def process_live_stream(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    live_topic: str = Form(...),
    email_recipients: Optional[str] = Form(None),
    order_file: Optional[UploadFile] = File(None)
):
    task_id = str(uuid.uuid4())

    temp_dir = tempfile.gettempdir()
    video_path = os.path.join(temp_dir, f"{task_id}_{video.filename}")

    with open(video_path, "wb") as f:
        content = await video.read()
        f.write(content)

    order_file_path = None
    if order_file:
        order_file_path = os.path.join(temp_dir, f"{task_id}_orders_{order_file.filename}")
        with open(order_file_path, "wb") as f:
            content = await order_file.read()
            f.write(content)

    recipients = []
    if email_recipients:
        recipients = [email.strip() for email in email_recipients.split(",")]

    processing_tasks[task_id] = {
        "status": "processing",
        "progress": 0,
        "message": "开始处理直播视频...",
        "result": None,
        "video_path": video_path,
        "order_file_path": order_file_path,
        "live_topic": live_topic,
        "email_recipients": recipients
    }

    background_tasks.add_task(
        run_pipeline_background,
        task_id,
        video_path,
        live_topic,
        order_file_path,
        recipients
    )

    return {"task_id": task_id, "status": "processing", "message": "任务已提交，正在处理中..."}


async def run_pipeline_background(
    task_id: str,
    video_path: str,
    live_topic: str,
    order_file_path: Optional[str],
    email_recipients: List[str]
):
    try:
        processing_tasks[task_id]["progress"] = 10
        processing_tasks[task_id]["message"] = "正在转写音频..."

        result = await pipeline.process_live_stream(
            video_path=video_path,
            live_topic=live_topic,
            order_file_path=order_file_path,
            email_recipients=email_recipients,
            report_output_dir=os.path.join(tempfile.gettempdir(), "live_reports")
        )

        processing_tasks[task_id]["progress"] = 100
        processing_tasks[task_id]["status"] = "completed"
        processing_tasks[task_id]["message"] = "处理完成"
        processing_tasks[task_id]["result"] = result

        if os.path.exists(video_path):
            os.remove(video_path)
        if order_file_path and os.path.exists(order_file_path):
            os.remove(order_file_path)

    except Exception as e:
        processing_tasks[task_id]["status"] = "failed"
        processing_tasks[task_id]["message"] = f"处理失败: {str(e)}"
        processing_tasks[task_id]["progress"] = 0


@app.get("/api/tasks/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    if task_id not in processing_tasks:
        raise HTTPException(status_code=404, detail="任务不存在")

    task = processing_tasks[task_id]
    return {
        "task_id": task_id,
        "status": task["status"],
        "progress": task["progress"],
        "message": task["message"],
        "result": task["result"]
    }


@app.get("/api/reports/{task_id}/download")
async def download_report(task_id: str, report_type: str = "markdown"):
    if task_id not in processing_tasks:
        raise HTTPException(status_code=404, detail="任务不存在")

    task = processing_tasks[task_id]
    if task["status"] != "completed" or not task["result"]:
        raise HTTPException(status_code=400, detail="报告尚未生成")

    filepath = task["result"].get("report_filepath" if report_type == "markdown" else "json_filepath")
    if not filepath or not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="报告文件不存在")

    return FileResponse(
        filepath,
        media_type="text/markdown" if report_type == "markdown" else "application/json",
        filename=os.path.basename(filepath)
    )


@app.post("/api/orders/mock")
async def generate_mock_orders(duration_seconds: int = 7200):
    order_data = order_service.generate_mock_order_data(duration_seconds)
    return {"order_data": order_data, "count": len(order_data)}


@app.post("/api/orders/analyze")
async def analyze_orders(order_data: OrderDataRequest):
    metrics = order_service.calculate_order_metrics(order_data.order_data)
    surges = order_service.find_order_surges(order_data.order_data)
    return {"metrics": metrics, "surges": surges}


@app.get("/api/tasks")
async def list_tasks():
    return {
        "tasks": [
            {
                "task_id": task_id,
                "status": task["status"],
                "progress": task["progress"],
                "message": task["message"],
                "live_topic": task.get("live_topic", "")
            }
            for task_id, task in processing_tasks.items()
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
