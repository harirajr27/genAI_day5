# Integrated AI Assistant

An end-to-end customer support AI assistant powered by FastAPI and Google Gemini. It answers questions from uploaded documents (RAG), queries CRM and order records via tool calls, enforces strict grounding to refuse out-of-scope queries, and drafts structured follow-up emails.

---

## Architecture Diagram

```mermaid
flowchart TD
    UI[Frontend Web UI<br/>HTML / JS] -->|HTTP POST /documents, /chat, /draft-email| API[FastAPI Backend]
    
    subgraph Core Services
        API -->|Semantic Search| VS[(Vector Store<br/>Document Chunks)]
        API -->|Customer & Order Lookup| CRM[CRM & Order Tools]
        API -->|Session & Chat History| PG[(PostgreSQL Database)]
    end
    
    API -->|Prompt + Context + Tool Outputs| LLM[Google Gemini API]
    LLM -->|Grounded Reply / Structured Email Draft| API
    API -->|JSON Response + Sources| UI
```

---

## Setup Steps

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd genAI
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install fastapi uvicorn google-genai pydantic python-dotenv pytest httpx python-multipart
   ```

---

## Environment Variables

Create a `.env` file in the project directory (never commit `.env` to Git):

```env
GEMINI_API_KEY=your_gemini_api_key_here
DATABASE_URL=postgresql://user:password@localhost:5432/assistant_db
```

| Variable | Required | Description |
| :--- | :---: | :--- |
| `GEMINI_API_KEY` | Yes | Google Gemini API key for chat and structured email generation |
| `DATABASE_URL` | Optional | PostgreSQL connection string for persistent session storage |

---

## How to Run

### 1. Start the Backend Server
```bash
cd day_5/firsthalf
uvicorn main:app --reload
```
The API will be available at `http://127.0.0.1:8000` (Swagger docs at `http://127.0.0`).

### 2. Start the Frontend UI
Open a second terminal:
```bash
cd day_5/firsthalf
python -m http.server 3000
```
Open `http://localhost:3000` in your browser.

### 3. Run Automated Tests
```bash
cd day_5/secondhalf
python test_e2e.py
pytest test_tools.py -v
```

---

## Example Questions to Try

* **Document Q&A:** *"What is the return policy window and warranty period?"*
* **CRM Tool Call:** *"Check CRM details and loyalty tier for customer CUST001."*
* **Order Tool Call:** *"What is the current status and ETA for order ORD101?"*
* **Grounded Refusal:** *"What is the CEO's personal phone number?"* *(Refuses safely when data is missing)*
* **Email Draft:** Click **Draft email** after a conversation to generate a formal or friendly summary email.

---

## E2E Test Results Summary

| # | Category | Result | Response Time | Tools Used |
|---|----------|--------|---------------|------------|
| 1 | Document | PASS | 0.90s | document_retriever |
| 2 | Document | PASS | 0.85s | document_retriever |
| 3 | Document | PASS | 0.73s | document_retriever |
| 4 | Unanswerable | PASS | 0.56s | document_retriever |
| 5 | Unanswerable | PASS | 0.60s | document_retriever |
| 6 | CRM | PASS | 0.70s | crm_tool |
| 7 | CRM | PASS | 0.72s | crm_tool |
| 8 | Order | PASS | 0.74s | order_tool |
| 9 | Order | PASS | 0.70s | order_tool |
| 10 | Email Draft | PASS | 0.99s | email_draft_tool |

### Key Fixes Applied During Testing
1. **Session Isolation:** Separated session IDs per test scenario so refusal responses on unanswerable questions do not bias subsequent tool-calling turns.
2. **Tool Context Grounding:** Updated the system prompt to explicitly treat `Tool Outputs` (CRM and Order records) as verified context alongside uploaded documents.
