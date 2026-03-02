import os
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

load_dotenv()

# ==========================================
# 知識庫定義：每組包含「資料庫路徑」與「原始文件」
# 若要新增一個知識庫，只需在此處新增一組 dict 即可。
# ==========================================
KNOWLEDGE_BASES = [
    {
        "db_path": "./chroma_db_default",
        "description": "商品目錄知識庫",
        "documents": [
            Document(
                page_content="【暢銷推薦：Python 程式設計入門】本書適合零基礎的初學者，從變數、迴圈到函式一步步帶領讀者入門。書末附有 50 道實作練習題，並提供線上解答。定價 NT$480，會員享 9 折優惠。目前庫存充足，下單後 1-2 個工作日出貨。",
                metadata={"source": "product_catalog.txt", "category": "programming"}
            ),
            Document(
                page_content="【新書上市：深入理解機器學習】本書涵蓋監督式學習、非監督式學習與強化學習三大領域，搭配大量圖表與 Jupyter Notebook 範例。適合有 Python 基礎的讀者。定價 NT$650，首刷限量贈送作者簽名書籤。",
                metadata={"source": "product_catalog.txt", "category": "ai"}
            ),
            Document(
                page_content="【會員權益說明】一般會員享全館 95 折、VIP 會員享 9 折並免運費。每消費 NT$100 累積 1 點紅利，滿 500 點可折抵 NT$50。生日當月加碼雙倍紅利。會員等級每年 1 月依前一年消費金額重新計算。",
                metadata={"source": "membership_guide.txt", "category": "membership"}
            ),
        ],
    },
    {
        "db_path": "./chroma_db_troubleshoot",
        "description": "常見問題排解知識庫",
        "documents": [
            Document(
                page_content="【帳號問題：忘記密碼無法登入】如果您忘記密碼，請在登入頁面點選「忘記密碼」，系統會寄送密碼重設信至您註冊時使用的 Email。若 5 分鐘內未收到信件，請檢查垃圾郵件匣。若仍有問題，請提供會員編號聯繫客服協助手動重設。",
                metadata={"source": "troubleshoot_guide.txt", "category": "account"}
            ),
            Document(
                page_content="【付款問題：信用卡扣款失敗】常見原因包含：(1) 卡片額度不足 (2) 銀行端擋海外交易 (3) 輸入的卡號或到期日有誤。建議先確認卡片資訊是否正確，或改用其他付款方式（ATM 轉帳、超商取貨付款）。若確認卡片無誤仍失敗，請聯繫發卡銀行確認是否被擋交易。",
                metadata={"source": "troubleshoot_guide.txt", "category": "payment"}
            ),
            Document(
                page_content="【退換貨說明：七天鑑賞期退貨流程】依消費者保護法，您可於收到商品後 7 天內申請退貨。請至「我的訂單」頁面點選「申請退貨」，填寫退貨原因後，系統會產生退貨單號與回寄地址。請將商品連同發票以原包裝寄回。退款將於收到退貨商品後 5-7 個工作日內退回原付款方式。",
                metadata={"source": "troubleshoot_guide.txt", "category": "return"}
            ),
        ],
    },
]


def build_all():
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    print("正在載入 Ollama Embedding 模型...")
    embeddings = OllamaEmbeddings(
        model="nomic-embed-text",
        base_url=base_url
    )

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=200,
        chunk_overlap=30
    )

    for kb in KNOWLEDGE_BASES:
        db_path = kb["db_path"]
        description = kb["description"]
        documents = kb["documents"]

        print(f"\n--- 建立: {description} ({db_path}) ---")

        splits = text_splitter.split_documents(documents)
        print(f"  切割完成，共 {len(splits)} 個文本區塊")

        Chroma.from_documents(
            documents=splits,
            embedding=embeddings,
            persist_directory=db_path
        )
        print(f"  寫入完成！")

    print("\n全部知識庫建立完成！")


if __name__ == "__main__":
    build_all()
