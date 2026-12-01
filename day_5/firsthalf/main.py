import os
from typing import Literal
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Integrated AI Assistant - Part 3")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:3000",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

session_history = {}
uploaded_docs = {}

class ChatRequest(BaseModel):
    session_id: str
    message: str

class DraftEmailRequest(BaseModel):
    session_id: str
    tone: Literal["formal", "friendly"] = "formal"

class EmailDraftResponse(BaseModel):
    subject: str = Field(description="Clear, polite subject line for the email")
    body: str = Field(description="Polite summary email with greeting, key points, and next steps")

@app.post("/documents")
async def upload_document(file: UploadFile = File(...)):
    try:
        content = await file.read()
        text_content = content.decode("utf-8", errors="ignore")
        uploaded_docs[file.filename] = text_content
        return {"filename": file.filename, "message": "Document uploaded successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload document: {str(e)}")

@app.post("/chat")
async def chat(request: ChatRequest):
    if request.session_id not in session_history:
        session_history[request.session_id] = []

    session_history[request.session_id].append({"role": "user", "content": request.message})

    sources = list(uploaded_docs.keys())
    doc_context = "\n\n".join([f"--- {name} ---\n{text[:2000]}" for name, text in uploaded_docs.items()])
    history_text = "\n".join([f"{m['role'].capitalize()}: {m['content']}" for m in session_history[request.session_id]])

    prompt = f"""
    You are a helpful AI assistant. Answer the user's message using the uploaded documents if relevant.
    
    Uploaded Documents Context:
    {doc_context if doc_context else "No documents uploaded."}
    
    Conversation History:
    {history_text}
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt,
        )
        reply = response.text
        session_history[request.session_id].append({"role": "assistant", "content": reply})

        return {
            "reply": reply,
            "sources": sources,
            "tool_calls": ["document_retriever" if sources else "direct_llm_response"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/draft-email", response_model=EmailDraftResponse)
async def draft_email(request: DraftEmailRequest):
    history = session_history.get(request.session_id)
    if not history:
        raise HTTPException(status_code=404, detail="No conversation found for this session yet. Send a message first!")

    formatted_chat = "\n".join([f"{msg['role'].capitalize()}: {msg['content']}" for msg in history])

    prompt = f"""
    Generate a polite summary email draft based on the conversation below.
    Tone: {request.tone}
    Include recipient greeting (if known), key points discussed, and next steps.
    Never send the email; return only the draft.

    Conversation:
    {formatted_chat}
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=EmailDraftResponse,
                temperature=0.3,
            ),
        )
        return response.parsed
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gemini API Error: {str(e)}")
