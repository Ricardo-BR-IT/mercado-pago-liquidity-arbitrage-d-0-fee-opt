# Mercado Pago Liquidity Arbitrage & D+0 Fee Optimizer (MERCADOPAGO)

Automates the real-time selection of payment liberation windows (D+0 vs D+14) based on daily cash flow velocity and calculates the exact net margin impact of PIX vs Credit Card fees to prevent hidden capital erosion. It reconciles payout discrepancies against API-reported fee structures to recover lost margin from miscalculated settlement dates.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/mercadopago/mercado-pago-liquidity-arbitrage-d-0-fee-opt
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/mercadopago/mercado-pago-liquidity-arbitrage-d-0-fee-opt/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/mercadopago/mercado-pago-liquidity-arbitrage-d-0-fee-opt`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/mercado-pago-liquidity-arbitrage-d-0-fee-opt/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
