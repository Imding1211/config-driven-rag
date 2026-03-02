# LangGraph RAG Customer Service Template

基於 **LangGraph + LangChain** 建構的模組化 RAG 客服系統模板。
採用設定檔驅動（Config-Driven）與工廠模式（Factory Pattern），讓你只需修改 `config.toml`，即可將同一套架構套用在任何業務領域，無需改動核心程式碼。

> 本專案以「線上書店客服」作為範例情境，展示架構的完整能力。

## Architecture

```mermaid
graph TD
    classDef startEnd fill:#333,stroke:#fff,stroke-width:2px,color:#fff;
    classDef llmNode fill:#9370DB,stroke:#fff,stroke-width:2px,color:#fff;
    classDef decision fill:#ff9900,stroke:#333,stroke-width:2px;
    classDef dbNode fill:#4285f4,stroke:#fff,stroke-width:2px,color:#fff;
    classDef actionNode fill:#34a853,stroke:#fff,stroke-width:2px,color:#fff;
    classDef note fill:#f9f9f9,stroke:#666,stroke-dasharray: 5 5;

    START((START)):::startEnd --> rewrite["問題改寫<br/>(rewrite_query)"]:::llmNode
    rewrite --> extract["資訊盤點<br/>(extract_slots)"]:::llmNode
    extract --> check_slots{"欄位齊全？"}:::decision

    check_slots -- "incomplete" --> ask["反問缺少資訊"]:::actionNode
    ask --> END((END)):::startEnd

    check_slots -- "complete" --> intent["意圖偵測<br/>(detect_intent)"]:::llmNode

    intent -- "商品諮詢" --> db1[("向量庫 1")]:::dbNode
    intent -- "問題排解" --> db2[("向量庫 2")]:::dbNode
    intent -- "訂單查詢" --> db3[("REST API")]:::dbNode
    intent -- "真人服務" --> human["轉接真人"]:::actionNode

    db1 --> c1{"充足？"}:::decision
    c1 -- "Yes" --> gen
    c1 -- "No" --> db2

    db2 --> c2{"充足？"}:::decision
    c2 -- "Yes" --> gen
    c2 -- "No" --> db3

    db3 --> c3{"充足？"}:::decision
    c3 -- "Yes" --> gen
    c3 -- "No" --> web[("Web Search")]:::dbNode

    web --> c4{"充足？"}:::decision
    c4 -- "Yes" --> gen
    c4 -- "No" --> human

    gen["LLM 生成回覆"]:::actionNode --> END
    human --> END

    subgraph Factory_Layer [工廠模式]
        direction LR
        f1[LLM Factory] -.-> rewrite & extract & intent & gen
        f2[Memory Factory] -.-> START
        f3[Retriever Factory] -.-> db1 & db2 & db3 & web
    end
    class Factory_Layer note
```

## Features

| 特性 | 說明 |
|------|------|
| **Config-Driven** | 所有業務邏輯（domain、意圖、資料庫、槽位）皆由 `config.toml` 驅動，換一個領域只需改設定檔 |
| **Fallback Chain** | 資料庫按優先順序自動降級：向量庫 → API → Web Search → 轉接真人 |
| **Intent Routing** | LLM 自動分類使用者意圖，直接跳到對應的資料來源，節省檢索時間 |
| **Slot Filling** | 自動盤點必填資訊，不足時生成反問句向使用者追問 |
| **Sufficiency Grading** | LLM 評估檢索結果是否足以回答 + 是否在業務範圍內，雙重把關 |
| **Multi-Provider** | LLM / Embedding / Memory 皆採用 Factory + Registry，可自由切換供應商 |
| **Async** | 所有 I/O 操作（LLM、API、向量庫）皆為非同步，效能友好 |
| **Conversation Memory** | 透過 LangGraph Checkpointer 支援多輪對話記憶，按 thread_id 隔離使用者 |

## Project Structure

```
.
├── config.toml                # 核心設定檔（驅動所有工廠與路由）
├── .env                       # 環境變數（API Keys 等機密資料）
├── main.py                    # 執行入口
├── build_db.py                # 一鍵建立所有向量知識庫
├── mock_api.py                # 模擬外部 API（測試用）
├── requirements.txt
│
├── core/
│   └── config.py              # 載入 TOML + .env，匯出設定變數
│
├── graph/
│   ├── state.py               # GraphState 狀態定義
│   ├── nodes.py               # 所有節點邏輯（改寫、盤點、偵測、生成…）
│   └── builder.py             # 組裝節點與條件路由，編譯出 LangGraph App
│
├── llms/                      # LLM Factory（Ollama / Gemini）
├── embeddings/                # Embedding Factory（Ollama）
├── retrievers/                # Retriever Factory（Chroma / API / Web Search）
├── memory/                    # Memory Factory（MemorySaver / SQLite / Postgres）
│
└── docs/                      # 詳細開發文件
    ├── 系統設定檔 (config.toml) 說明文件.md
    ├── 系統架構與流程圖.md
    └── 系統擴充開發指南.md
```

## Quick Start

### 1. 安裝套件

```bash
pip install -r requirements.txt
```

### 2. 啟動 Ollama（本地 LLM + Embedding）

```bash
ollama pull gemma3:4b
ollama pull nomic-embed-text
```

### 3. 設定環境變數

複製 `.env.example` 或直接編輯 `.env`：

```env
# 若使用 Gemini 作為 LLM，填入你的 API Key
GEMINI_API_KEY="your-gemini-api-key-here"

# Mock API 測試用網址
ORDER_API_URL="http://localhost:8000/v1/status"
ORDER_API_TOKEN="test_token_5566"
```

### 4. 建立向量知識庫

```bash
python build_db.py
```

### 5. 執行系統

```bash
python main.py
```

### 6.（可選）啟動 Mock API

```bash
uvicorn mock_api:app --port 8000
```

## How to Adapt to Your Domain

只需要三個步驟，就能將本模板套用到你自己的業務領域：

### Step 1 — 修改 `config.toml`

```toml
[system]
domain = "你的業務領域描述"

[required_slots]
your_slot_1 = "欄位描述，給 LLM 看的提示。"
your_slot_2 = "另一個欄位描述。"

[[intents]]
name = "your_intent"
description = "意圖描述"
target = "db_your_database"
```

### Step 2 — 準備知識庫文件

編輯 `build_db.py`，將 `KNOWLEDGE_BASES` 裡的文件替換成你的領域資料，然後執行：

```bash
python build_db.py
```

### Step 3 — 完成

不需要改動 `graph/`、`retrievers/`、`llms/` 等核心程式碼。

## Extending the System

本系統採用 **Registry Pattern**，擴充新的供應商只需要兩步：

1. 在對應資料夾新增 `.py` 檔案（例如 `llms/openai_model.py`）
2. 在該資料夾的 `__init__.py` 中註冊

詳細規範請參考 [`docs/系統擴充開發指南.md`](docs/系統擴充開發指南.md)。

## Tech Stack

- [LangGraph](https://github.com/langchain-ai/langgraph) — 對話流程編排
- [LangChain](https://github.com/langchain-ai/langchain) — LLM / Embedding / Retriever 抽象層
- [ChromaDB](https://github.com/chroma-core/chroma) — 向量資料庫
- [Ollama](https://ollama.com/) — 本地 LLM 推論
- [FastAPI](https://fastapi.tiangolo.com/) — Mock API 伺服器

## License

MIT
