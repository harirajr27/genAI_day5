import time
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def post_with_retry(endpoint, payload, retries=4):
    for attempt in range(retries):
        res = client.post(endpoint, json=payload)
        if res.status_code == 200:
            return res
        err_text = str(res.json())
        if "503" in err_text or "429" in err_text:
            wait_sec = 15 if "429" in err_text else 4
            time.sleep(wait_sec)
            continue
        return res
    return res

def run_e2e_tests():
    sample_doc = b"Return Policy: Items can be returned within 30 days. Support hours are 9 AM to 6 PM IST. Warranty covers 1 year."
    client.post("/documents", files={"file": ("policy.txt", sample_doc, "text/plain")})

    scenarios = [
        {"id": 1, "type": "Document", "query": "What is the return policy window?", "expected": "30"},
        {"id": 2, "type": "Document", "query": "What are the support hours?", "expected": "9 am"},
        {"id": 3, "type": "Document", "query": "How long is the warranty?", "expected": "1 year"},
        {"id": 4, "type": "Unanswerable", "query": "What is the CEO's personal phone number?", "expected": "not"},
        {"id": 5, "type": "Unanswerable", "query": "What is the weather in Tokyo tomorrow?", "expected": "not"},
        {"id": 6, "type": "CRM", "query": "Check CRM details for customer CUST001", "expected": "rahul"},
        {"id": 7, "type": "CRM", "query": "What loyalty tier is CUST002 in?", "expected": "silver"},
        {"id": 8, "type": "Order", "query": "What is the status of order ORD101?", "expected": "shipped"},
        {"id": 9, "type": "Order", "query": "When is the ETA for order ORD102?", "expected": "monday"},
        {"id": 10, "type": "Email Draft", "query": "DRAFT_EMAIL", "expected": "rahul"},
    ]

    results = []

    print("Running 10 E2E Scenarios...", flush=True)
    for sc in scenarios:
        start = time.time()
        sid = "e2e_session_6" if sc["id"] in (6, 10) else f"e2e_session_{sc['id']}"
        if sc["query"] == "DRAFT_EMAIL":
            res = post_with_retry("/draft-email", {"session_id": sid, "tone": "formal"})
            elapsed = round(time.time() - start, 2)
            data = res.json()
            output = f"{data.get('subject', '')} {data.get('body', '')}" if res.status_code == 200 else str(data)
            tools = ["email_draft_tool"]
        else:
            res = post_with_retry("/chat", {"session_id": sid, "message": sc["query"]})
            elapsed = round(time.time() - start, 2)
            data = res.json()
            output = data.get("reply", "") if res.status_code == 200 else str(data)
            tools = data.get("tools_used", [])

        passed = res.status_code == 200 and sc["expected"].lower() in output.lower()
        status_str = "PASS" if passed else f"FAIL ({res.status_code}: {output[:60]})"
        print(f"Scenario {sc['id']}/10 ({sc['type']}): {status_str} [{elapsed}s]", flush=True)
        results.append({
            "id": sc["id"],
            "type": sc["type"],
            "status": "PASS" if passed else "FAIL",
            "time": f"{elapsed}s",
            "tools": ", ".join(tools)
        })
        time.sleep(2)

    print("\n| # | Category | Result | Response Time | Tools Used |")
    print("|---|----------|--------|---------------|------------|")
    for r in results:
        print(f"| {r['id']} | {r['type']} | {r['status']} | {r['time']} | {r['tools']} |")

if __name__ == "__main__":
    run_e2e_tests()
