from fastapi import FastAPI, Query, Header
from typing import Optional

app = FastAPI(title="Mock API")

@app.get("/v1/status")
async def get_status(
    keyword: str = Query(..., description="使用者的查詢關鍵字"),

    authorization: Optional[str] = Header(None)
):
    print(f"\n[Mock API 收到請求] 關鍵字: {keyword}")
    if authorization:
        print(f"  └ 收到驗證碼: {authorization}")
    else:
        print("  └ (沒有收到驗證碼)")

    if "訂單" in keyword:
        fake_result = "您的訂單 (編號: BK-20240501) 目前已出貨，預計明天下午由宅配通送達。內含《Python 程式設計入門》x1。"
    elif "退貨" in keyword or "退款" in keyword:
        fake_result = "您的退貨申請 (單號: RT-3344) 已審核通過，退款將於 5-7 個工作日內退回原付款帳戶。"
    else:
        fake_result = "很抱歉，在訂單系統中查無相關資訊，請提供您的訂單編號。"

    return {
        "status": "success",
        "message": fake_result
    }
