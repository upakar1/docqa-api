# routes/conversation.py

from fastapi import APIRouter, Form, HTTPException
from bson import ObjectId
from datetime import datetime
import uuid
from config import db
from utils.llm import query_llm

router = APIRouter()

# -----------------------------
# 1️⃣ Create a conversation
# -----------------------------
@router.post("/conversation")
async def create_conversation(file_id: str = Form(...)):
    try:
        conversation_data = {
            "conversation_id": str(uuid.uuid4()),  # unique ID
            "file_id": file_id,
            "chat": [],
            "created_at": datetime.utcnow()
        }
        result = db.conversation.insert_one(conversation_data)  # ✅ collection name
        return {"conversation_id": conversation_data["conversation_id"], "_id": str(result.inserted_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------------
# 2️⃣ Add a chat to a conversation
# -----------------------------
@router.post("/conversation/{conversation_id}")
async def add_chat_to_conversation(conversation_id: str, user_query: str = Form(...)):
    try:
        conversation = db.conversation.find_one({"conversation_id": conversation_id})
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        file_id = conversation.get("file_id")
        if not file_id:
            raise HTTPException(status_code=400, detail="Associated file_id not found in conversation")

        # Fetch OCR plain text for context
        ocr_doc = db.ocr.find_one({"file_id": ObjectId(file_id)})
        if not ocr_doc or "words" not in ocr_doc:
            document_text = ""
        else:
            words_sorted = sorted(
                ocr_doc["words"],
                key=lambda w: (w.get("top", 0), w.get("left", 0))
            )
            document_text = " ".join(word["text"] for word in words_sorted if word.get("text"))

        # Build prompt for LLM
        prompt_messages = [
            {
                "role": "system",
                "content": (
                    "You are a chatbot. You are provided with this document context to chat with. "
                    "Do not answer any question that is not within the context of the document. "
                    f"Context of document: {document_text}"
                )
            },
            {
                "role": "user",
                "content": user_query
            }
        ]

        # Call LLM API to get answer
        answer = await query_llm(prompt_messages)

        # Store question and answer with timestamp
        chat_entry = {
            "question": user_query,
            "answer": answer,
            "created_at": datetime.utcnow()
        }

        db.conversation.update_one(
            {"conversation_id": conversation_id},
            {"$push": {"chat": chat_entry}}
        )

        return chat_entry

    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -----------------------------
# 3️⃣ Get all messages in a conversation
# -----------------------------
@router.get("/conversation/{conversation_id}")
async def get_conversation_messages(conversation_id: str):
    try:
        conversation = db.conversation.find_one({"conversation_id": conversation_id})
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        chat_list = [
            {
                "question": msg["question"],
                "answer": msg["answer"],
                "created_at": msg["created_at"].isoformat() if isinstance(msg["created_at"], datetime) else msg["created_at"]
            }
            for msg in conversation.get("chat", [])
        ]

        return chat_list

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------------
# 4️⃣ Delete a conversation
# -----------------------------
@router.delete("/conversation/{conversation_id}")
async def delete_conversation(conversation_id: str):
    try:
        result = db.conversation.delete_one({"conversation_id": conversation_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Conversation not found")

        return {"message": "Your conversation has been deleted"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
