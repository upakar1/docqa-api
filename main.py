from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from database import get_database
from PIL import Image
import pytesseract
import io
import os
from datetime import datetime
from bson import ObjectId
from routes import ocr,conversation

app = FastAPI()

app.include_router(ocr.router)  
app.include_router(conversation.router)

db = get_database()
file_metadata_col = db["file_metadata"]
ocr_col = db["ocr"]

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ===== Updated OCR Upload endpoint (POST /ocr) =====
@app.post("/ocr")
async def ocr_endpoint(file: UploadFile = File(...)):
    try:
        # 1. Extract filename
        filename = file.filename

        # 2. Save file locally
        file_bytes = await file.read()
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        saved_filepath = os.path.join(UPLOAD_DIR, f"{timestamp}_{filename}")
        with open(saved_filepath, "wb") as f:
            f.write(file_bytes)

        # 3. Store file metadata
        file_meta = {
            "filename": filename,
            "filepath": saved_filepath,
            "uploaded_at": datetime.utcnow()
        }
        insert_result = await file_metadata_col.insert_one(file_meta)
        file_id = insert_result.inserted_id

        # 4. Perform OCR
        image = Image.open(io.BytesIO(file_bytes))
        ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)

        words = []
        n_boxes = len(ocr_data['level'])
        for i in range(n_boxes):
            text = ocr_data['text'][i].strip()
            if text:
                word_info = {
                    "text": text,
                    "left": ocr_data['left'][i],
                    "top": ocr_data['top'][i],
                    "width": ocr_data['width'][i],
                    "height": ocr_data['height'][i],
                    "conf": ocr_data['conf'][i],
                    "line_num": ocr_data['line_num'][i],
                    "block_num": ocr_data['block_num'][i],
                    "par_num": ocr_data['par_num'][i],
                }
                words.append(word_info)

        # 5. Store OCR result linked to file_id
        await ocr_col.insert_one({
            "file_id": file_id,
            "words": words
        })

        return JSONResponse(content={"message": "OCR completed successfully"})

    except Exception as e:
        print("OCR Error:", e)
        return JSONResponse(content={"message": "OCR failed"}, status_code=500)

# ===== GET OCR data by file_id =====
@app.get("/ocr/{file_id}")
async def get_ocr_data(file_id: str):
    try:
        if not ObjectId.is_valid(file_id):
            raise HTTPException(status_code=400, detail="Invalid file_id format")

        oid = ObjectId(file_id)
        ocr_doc = await ocr_col.find_one({"file_id": oid})

        if not ocr_doc:
            raise HTTPException(status_code=404, detail="OCR data not found for this file_id")

        return {
            "file_id": str(ocr_doc["file_id"]),
            "words": ocr_doc["words"]
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        print("Fetch OCR Error:", e)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===== DELETE OCR and file metadata by file_id =====
@app.delete("/ocr/{file_id}")
async def delete_ocr_data(file_id: str):
    try:
        if not ObjectId.is_valid(file_id):
            return JSONResponse(content={"message": "Invalid file_id format"}, status_code=400)

        oid = ObjectId(file_id)

        ocr_delete_result = await ocr_col.delete_one({"file_id": oid})

        file_meta_doc = await file_metadata_col.find_one({"_id": oid})
        if file_meta_doc:
            file_path = file_meta_doc.get("filepath")
            if file_path and os.path.exists(file_path):
                os.remove(file_path)

            await file_metadata_col.delete_one({"_id": oid})

        if ocr_delete_result.deleted_count == 1:
            return JSONResponse(content={"message": "OCR deleted successfully"})
        else:
            return JSONResponse(content={"message": "OCR deletion failed"}, status_code=404)
    except Exception as e:
        print("Delete OCR Error:", e)
        return JSONResponse(content={"message": "OCR deletion failed"}, status_code=500)

# ===== GET plain text from OCR words by file_id =====
@app.get("/text/{file_id}")
async def get_plain_text(file_id: str):
    try:
        if not ObjectId.is_valid(file_id):
            raise HTTPException(status_code=400, detail="Invalid file_id format")

        oid = ObjectId(file_id)
        ocr_doc = await ocr_col.find_one({"file_id": oid})

        if not ocr_doc or "words" not in ocr_doc:
            raise HTTPException(status_code=404, detail="OCR data not found for this file_id")

        words = ocr_doc["words"]
        words_sorted = sorted(words, key=lambda w: (w['top'], w['left']))
        plain_text = " ".join(word["text"] for word in words_sorted)

        return {"file_id": file_id, "text": plain_text}

    except HTTPException as he:
        raise he
    except Exception as e:
        print("Get Plain Text Error:", e)
        raise HTTPException(status_code=500, detail="Internal server error")
