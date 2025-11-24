import os
import uvicorn
import uuid
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse

# 얼굴 등록/탐지/매칭 기능
from api_service import register_face, detect_and_match, reload_registry

# 모자이크 엔진
from studio_image import process_image
from studio_video import process_video

# ----------------------------------------
# 앱 생성
# ----------------------------------------
app = FastAPI(title="Mozik AI Server (Final Version)")

# CORS (KT Cloud 웹 서버가 언제든 호출 가능하도록)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],     # 필요하면 KT Cloud 도메인으로 제한 가능
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# temp 디렉토리 생성
os.makedirs("temp", exist_ok=True)


# ----------------------------------------
# 0. 헬스 체크
# ----------------------------------------
@app.get("/api/health")
async def api_health():
    return {"status": "ok", "message": "Mozik AI Server Running"}


# ----------------------------------------
# 1. 얼굴 등록
# ----------------------------------------
@app.post("/api/face/register")
async def api_face_register(
    file: UploadFile = File(...),
    name: str = Form(...),
):
    img_bytes = await file.read()
    result = register_face(img_bytes, name)
    return JSONResponse(result)


# ----------------------------------------
# 2. 얼굴 탐지 + 매칭
# ----------------------------------------
@app.post("/api/detect/face")
async def api_detect_face(
    file: UploadFile = File(...),
):
    img_bytes = await file.read()
    result = detect_and_match(img_bytes)
    return JSONResponse(result)


# ----------------------------------------
# 3. FaceRegistry 리로드
# ----------------------------------------
@app.post("/api/face/reload")
async def api_face_reload():
    result = reload_registry()
    return JSONResponse(result)


# ----------------------------------------
# 4. 이미지 모자이크 API
#    KT Cloud에서 이미지 업로드 시 호출
# ----------------------------------------
@app.post("/api/mosaic/image")
async def api_mosaic_image(
    file: UploadFile = File(...),
    blur_strength: int = Form(25),     # 기본값 25
):
    ext = os.path.splitext(file.filename)[1] or ".jpg"

    in_path = f"temp/in_{uuid.uuid4().hex}{ext}"
    out_path = f"temp/out_{uuid.uuid4().hex}{ext}"

    # 업로드 파일 저장
    with open(in_path, "wb") as f:
        f.write(await file.read())

    # 모자이크 처리
    process_image(
        input_path=in_path,
        output_path=out_path,
        blur_strength=int(blur_strength)
    )

    return FileResponse(
        out_path,
        media_type="image/jpeg",
        filename="mosaic.jpg"
    )


# ----------------------------------------
# 5. 영상 모자이크 API
#    KT Cloud에서 영상 업로드 시 호출
# ----------------------------------------
@app.post("/api/mosaic/video")
async def api_mosaic_video(
    file: UploadFile = File(...),
    blur_strength: int = Form(25),
):
    ext = os.path.splitext(file.filename)[1] or ".mp4"

    in_path = f"temp/in_{uuid.uuid4().hex}{ext}"
    out_path = f"temp/out_{uuid.uuid4().hex}.mp4"

    # 업로드 파일 저장
    with open(in_path, "wb") as f:
        f.write(await file.read())

    # 모자이크 처리
    process_video(
        input_path=in_path,
        output_path=out_path,
        blur_strength=int(blur_strength)
    )

    return FileResponse(
        out_path,
        media_type="video/mp4",
        filename="mosaic.mp4"
    )


# ----------------------------------------
# 6. 서버 실행
# ----------------------------------------
if __name__ == "__main__":
    # 실습실 WSL 기본 포트 = 8000
    # 여기서 0.0.0.0:8000 로 실행하면
    # 역터널 5000을 통해 KT Cloud에서 접근 가능
    uvicorn.run("app:app", host="0.0.0.0", port=8000)
