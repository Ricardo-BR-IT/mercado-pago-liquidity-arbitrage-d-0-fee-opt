import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

@pytest.fixture
def base_tenant():
    return {"tenant_id": "T-123", "access_token": "test_token"}

def test_calculate_liquidity_impact_precision():
    """Test 1: Verify exact numeric invariants for liquidity calculation."""
    payload = {
        "merchant_id": "MP-992837465",
        "current_fee_rate": 0.0499,
        "daily_transaction_volume": 15000.5,
        "cost_of_capital_percentage": 0.012
    }
    result = execute_action("calculate_liquidity_impact", payload, {})
    
    # 15000.5 * 0.0499 = 748.52495 -> 748.5250
    # 15000.5 * 0.012 = 180.006
    # 15000.5 - 748.5250 - 180.006 = 14071.969
    assert result["gross_fee"] == 748.5250
    assert result["capital_cost"] == 180.0060
    assert result["net_profit"] == 14071.9690

def test_optimize_liberation_window_logic(base_tenant):
    """Test 2: Verify B2B edge cases for window optimization."""
    # High volume, high cost of capital: D14 should be better
    payload = {
        "merchant_id": "MP-123456789",
        "daily_transaction_volume": 100000.0,
        "current_fee_rate": 0.05,
        "cost_of_capital_percentage": 0.01,
        "enable_auto_switch": True
    }
    res = execute_action("optimize_liberation_window", payload, base_tenant)
    
    assert res["recommended_window"] == 14
    assert res["auto_switch_enabled"] is False
    assert "d0_projection" in res
    assert "d14_projection" in res

def test_handle_webhook_events():
    """Test 3: Verify webhook classification."""
    payload = {"merchant_id": "MP-111222333", "id": "12345"}
    
    # Valid event
    res1 = handle_webhook("invoice.payment_failed", payload, {})
    assert res1["handled"] is True
    assert res1["action_taken"] == "trigger_pix_fallback_notification"
    
    # Valid event standard
    res2 = handle_webhook("payment.updated", payload, {})
    assert res2["handled"] is True
    assert res2["status"] == "processed"
    
    # Invalid event
    res3 = handle_webhook("unknown.event", payload, {})
    assert res3["handled"] is False

def test_boundary_and_invalid_inputs():
    """Test 4: Resilience against invalid IDs and zero values."""
    # Invalid Merchant ID
    with pytest.raises(ValueError, match="Invalid Merchant ID format"):
        execute_action("calculate_liquidity_impact", {"merchant_id": "INVALID"}, {})
    
    # Zero volume
    payload = {
        "merchant_id": "MP-000000000",
        "daily_transaction_volume": 0,
        "current_fee_rate": 0.0
    }
    res = execute_action("calculate_liquidity_impact", payload, {})
    assert res["net_profit"] == 0.0
    
    # Unknown action
    res_unknown = execute_action("invalid_action", {"merchant_id": "MP-123456789"}, {})
    assert res_unknown["error"] == "Unknown action"

def test_reconcile_payout_settlement():
    """Test 5: Verify reconciliation structure."""
    res = execute_action("reconcile_payout_settlement", {"merchant_id": "MP-999999999"}, {})
    assert res["status"] == "reconciled"
    assert res["discrepancy"] == 0.0
    assert "timestamp" in res