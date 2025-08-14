from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from config import db, UPLOAD_DIR
from utils.pdf_utils import pdf_to_images
from utils.ocr_utils import run_ocr_on_image
import os, io, uuid
from PIL import Image

router = APIRouter()

@router.post("/ocr")
async def ocr_endpoint(file: UploadFile = File(...)):
    try:
        file_bytes = await file.read()
        if not file_bytes:
            raise HTTPException(status_code=400, detail="Empty file uploaded")

        # Detect file type by magic bytes
        if file_bytes[:4] == b"%PDF":
            file_type = "pdf"
        elif file_bytes.startswith(b"\xFF\xD8"):
            file_type = "jpg"
        elif file_bytes.startswith(b"\x89PNG"):
            file_type = "png"
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format")

        # Save uploaded file
        file_id = str(uuid.uuid4())
        saved_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")
        with open(saved_path, "wb") as f:
            f.write(file_bytes)

        # Store metadata
        db["file_metadata"].insert_one({
            "file_id": file_id,
            "filename": file.filename,
            "filepath": saved_path
        })

        ocr_results = []
        total_y_offset = 0

        if file_type == "pdf":
            images = pdf_to_images(file_bytes)
            for page_num, img in enumerate(images, start=1):
                ocr_results.extend(run_ocr_on_image(img, page_num, total_y_offset))
                total_y_offset += img.height
        else:
            img = Image.open(io.BytesIO(file_bytes))
            ocr_results.extend(run_ocr_on_image(img))

        # Store OCR data
        db["ocr"].insert_one({
            "file_id": file_id,
            "ocr_data": ocr_results
        })

        return JSONResponse({"file_id": file_id, "message": "OCR completed successfully"})

    except Exception as e:
        print("OCR Error:", e)
        raise HTTPException(status_code=500, detail="OCR processing failed")
