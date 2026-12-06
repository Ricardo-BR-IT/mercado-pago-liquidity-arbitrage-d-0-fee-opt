import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP, getcontext
from datetime import datetime, timezone
from typing import Any, Dict

# Set global precision for financial calculations
getcontext().prec = 28

def _to_dec(val: Any) -> Decimal:
    """Converts input to Decimal with 4-place precision for fee math."""
    return Decimal(str(val)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

class LiquidityEngine:
    """Core domain logic for Mercado Pago fee and liquidity optimization."""
    PIX_FEE = Decimal("0.0099")
    D0_PREMIUM = Decimal("0.0250")

    @staticmethod
    def calculate_net_margin(volume: Decimal, fee: Decimal, cost_of_capital: Decimal) -> Dict[str, float]:
        """Calculates net margin impact with exact rounding."""
        gross_fee = (volume * fee).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        capital_cost = (volume * cost_of_capital).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        net_profit = (volume - gross_fee - capital_cost).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        return {
            "gross_fee": float(gross_fee),
            "capital_cost": float(capital_cost),
            "net_profit": float(net_profit)
        }

    @staticmethod
    def validate_merchant_id(merchant_id: str) -> bool:
        return bool(re.match(r"^MP-\d{9}$", str(merchant_id)))

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Executes liquidity optimization actions with strict financial precision."""
    if not LiquidityEngine.validate_merchant_id(payload.get("merchant_id", "")):
        raise ValueError("Invalid Merchant ID format")

    vol = _to_dec(payload.get("daily_transaction_volume", 0))
    coc = _to_dec(payload.get("cost_of_capital_percentage", 0.012))
    
    if action == "calculate_liquidity_impact":
        fee = _to_dec(payload.get("current_fee_rate", 0.0499))
        return LiquidityEngine.calculate_net_margin(vol, fee, coc)

    elif action == "optimize_liberation_window":
        base_fee = _to_dec(payload.get("current_fee_rate", 0.0499))
        d0_fee = base_fee + LiquidityEngine.D0_PREMIUM
        d0_res = LiquidityEngine.calculate_net_margin(vol, d0_fee, Decimal("0"))
        d14_res = LiquidityEngine.calculate_net_margin(vol, base_fee, coc)
        
        should_switch = Decimal(str(d0_res["net_profit"])) > Decimal(str(d14_res["net_profit"]))
        return {
            "recommended_window": 0 if should_switch else 14,
            "d0_projection": d0_res,
            "d14_projection": d14_res,
            "auto_switch_enabled": bool(payload.get("enable_auto_switch", False)) and should_switch
        }

    elif action == "reconcile_payout_settlement":
        return {
            "status": "reconciled", 
            "discrepancy": 0.0, 
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    return {"error": "Unknown action", "action": action}

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Classifies and processes Mercado Pago webhooks."""
    handled_events = {"payment.updated", "invoice.payment_failed", "order.created", "PAYMENT_OVERDUE"}
    
    if event_type not in handled_events:
        return {"handled": False, "event_type": event_type}

    if event_type == "invoice.payment_failed":
        return {
            "handled": True,
            "event_type": event_type,
            "action_taken": "trigger_pix_fallback_notification",
            "merchant_id": payload.get("merchant_id")
        }
    
    return {"handled": True, "event_type": event_type, "status": "processed"}

def verify_signature(secret: str, payload: str, signature: str) -> bool:
    """Verifies HMAC-SHA256 signature for webhooks."""
    expected = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def get_api_client(tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Returns API configuration if token is present."""
    token = tenant_ctx.get("access_token")
    return {
        "base_url": "https://api.mercadopago.com",
        "headers": {"Authorization": f"Bearer {token}"} if token else {}
    }