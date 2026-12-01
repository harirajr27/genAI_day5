import os
from typing import Literal
from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Integrated AI Assistant - Part 4")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

session_history = {}
uploaded_docs = {}

CRM_DB = {
    "CUST001": {"name": "Rahul Sharma", "loyalty_tier": "Gold", "email": "rahul@example.com"},
    "CUST002": {"name": "Priya Nair", "loyalty_tier": "Silver", "email": "priya@example.com"},
}


ORDERS_DB = {
    "ORD101": {"customer_id": "CUST001", "status": "Shipped", "eta": "Friday"},
    "ORD102": {"customer_id": "CUST002", "status": "Processing", "eta": "Monday"},
}

def get_crm_info(customer_id: str) -> dict:
    return CRM_DB.get(customer_id.upper(), {"error": "Customer not found"})

def get_order_info(order_id: str) -> dict:
    return ORDERS_DB.get(order_id.upper(), {"error": "Order not found"})

class ChatRequest(BaseModel):
    session_id: str
    message: str

class DraftEmailRequest(BaseModel):
    session_id: str
    tone: Literal["formal", "friendly"] = "formal"

class EmailDraftResponse(BaseModel):
    subject: str = Field(description="Clear subject line")
    body: str = Field(description="Polite summary email")

@app.post("/documents")
async def upload_document(file: UploadFile = File(...)):
    content = await file.read()
    uploaded_docs[file.filename] = content.decode("utf-8", errors="ignore")
    return {"filename": file.filename, "status": "uploaded"}

@app.post("/chat")
async def chat(request: ChatRequest):
    if request.session_id not in session_history:
        session_history[request.session_id] = []

    session_history[request.session_id].append({"role": "user", "content": request.message})
    msg_upper = request.message.upper()
    tools_used = []
    tool_context = ""

    for cid in CRM_DB:
        if cid in msg_upper:
            tools_used.append("crm_tool")
            tool_context += f"\nCRM Data: {get_crm_info(cid)}"

    for oid in ORDERS_DB:
        if oid in msg_upper:
            tools_used.append("order_tool")
            tool_context += f"\nOrder Data: {get_order_info(oid)}"

    if uploaded_docs and not tools_used:
        tools_used.append("document_retriever")

    doc_context = "\n".join([f"{k}: {v[:1500]}" for k, v in uploaded_docs.items()])
    history_text = "\n".join([f"{m['role']}: {m['content']}" for m in session_history[request.session_id]])

    prompt = f"""
    You are a customer support AI assistant. Use the provided Documents and Tool Outputs to answer the user's question directly and accurately.
    If Tool Outputs contain CRM Data or Order Data, use those exact values to answer.
    Only say "I do not have enough information to answer that." if the answer is completely missing from BOTH Documents and Tool Outputs.
    
    Documents:
    {doc_context if doc_context else "None"}
    
    Tool Outputs:
    {tool_context if tool_context else "None"}
    
    Conversation:
    {history_text}
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        reply = response.text
        session_history[request.session_id].append({"role": "assistant", "content": reply})
        return {"reply": reply, "tools_used": tools_used if tools_used else ["none"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/draft-email", response_model=EmailDraftResponse)
async def draft_email(request: DraftEmailRequest):
    history = session_history.get(request.session_id)
    if not history:
        raise HTTPException(status_code=404, detail="Session not found")

    formatted_chat = "\n".join([f"{m['role']}: {m['content']}" for m in history])
    prompt = f"Draft a {request.tone} summary email based on:\n{formatted_chat}"

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=EmailDraftResponse,
                temperature=0.3,
            ),
        )
        return response.parsed
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
