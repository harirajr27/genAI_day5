from unittest.mock import patch
from fastapi.testclient import TestClient
import app as app_module

client = TestClient(app_module.app)

@patch("app.get_crm_info")
@patch("app.client.models.generate_content")
def test_crm_tool_mocked(mock_llm, mock_crm):
    mock_crm.return_value = {"name": "Mocked User", "tier": "Platinum", "email": "mock@test.com"}
    mock_llm.return_value.text = "Mocked User is in the Platinum tier."

    res = client.post("/chat", json={"session_id": "unit_1", "message": "Get CRM for CUST001"})
    assert res.status_code == 200
    assert "crm_tool" in res.json()["tools_used"]
    mock_crm.assert_called_once_with("CUST001")

@patch("app.get_order_info")
@patch("app.client.models.generate_content")
def test_order_tool_mocked(mock_llm, mock_order):
    mock_order.return_value = {"customer_id": "CUST001", "status": "Delivered", "eta": "Today"}
    mock_llm.return_value.text = "Order ORD101 status is Delivered."

    res = client.post("/chat", json={"session_id": "unit_2", "message": "Track order ORD101"})
    assert res.status_code == 200
    assert "order_tool" in res.json()["tools_used"]
    mock_order.assert_called_once_with("ORD101")
