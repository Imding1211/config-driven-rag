# main.py
import logging
import asyncio

logging.getLogger("curl_cffi").setLevel(logging.ERROR)

from graph.builder import app

async def run_test(query, thread_id="user_123"):
    print(f"\n======================================")
    print(f">>> [{thread_id}] 測試問題: {query}")

    inputs = {"question": query, "standalone_query": "", "context": "", "answer": "", "intent": "", "slots": {}}
    config = {"configurable": {"thread_id": thread_id}}

    final = await app.ainvoke(inputs, config=config)

    print(f"*** 最終結果 ***\n{final['answer']}")
    print(f"\n[目前收集到的資訊]: {final.get('slots', {})}")
    print(f"[路徑追蹤]: {' -> '.join(final['history'])}")
    print(f"======================================\n")

if __name__ == "__main__":
    async def main():
        # 模擬一個沒有上下文的全新使用者
        await run_test("請問有推薦的 Python 入門書嗎？", thread_id="user_A")

    asyncio.run(main())
