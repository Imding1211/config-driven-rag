import json
import re
from typing import Literal
from core.config import DB_CONFIG, LLM_CONFIG, INTENTS_CONFIG, REQUIRED_SLOTS, SYSTEM_CONFIG
from graph.state import GraphState
from retrievers import get_retriever
from llms import get_llm

llm = get_llm(LLM_CONFIG)

def parse_llm_json(text: str) -> dict:
    """工具函數：從 LLM 的回覆中安全地提取 JSON"""
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    return {}

async def extract_slots(state: GraphState):
    print("  [資訊盤點] 正在檢查是否有遺漏的必填資訊...")
    
    if not REQUIRED_SLOTS:
        return {"history": ["extract_slots"]}
        
    current_slots = state.get("slots", {})
    if current_slots is None:
        current_slots = {}

    slots_description = "\n".join([f"- {k}: {v}" for k, v in REQUIRED_SLOTS.items()])
    
    prompt = f"""
    You are an information extraction assistant.
    Extract the following required information from the Latest Query.
    
    Required Information to extract:
    {slots_description}
    
    Latest Query: {state.get('standalone_query', state['question'])}
    
    Output ONLY a valid JSON object. Keys must be the required information names.
    - If a value is found in the query, output the string.
    - If the user explicitly states they do not know or cannot provide the information, output "UNKNOWN".
    - If the information is simply not mentioned yet, output null.
    
    Example: {{"member_id": "UNKNOWN", "product_name": null}}
    """
    
    response = await llm.ainvoke(prompt)
    extracted = parse_llm_json(response.content.strip())
    
    updated_slots = {**current_slots}
    for key, value in extracted.items():
        if value is not None and value != "null":
            updated_slots[key] = value
            print(f"  [盤點結果] 欄位 {key} 更新為 -> '{value}'")
            
    return {"slots": updated_slots, "history": ["extract_slots"]}

async def ask_missing_slots(state: GraphState):
    print("  [LLM 生成中] 發現遺漏資訊，正在生成反問句...")
    current_slots = state.get("slots", {})
    
    # 找出還缺少的欄位
    missing_keys = [k for k in REQUIRED_SLOTS.keys() if not current_slots.get(k)]
    missing_descriptions = [REQUIRED_SLOTS[k] for k in missing_keys]
    
    prompt = f"""
    你是一位親切的客服人員。使用者問了一個問題，但我們需要更多資訊才能協助他。
    請根據以下缺少的資訊，產生一句「親切的反問句」來詢問使用者。
    
    缺少的資訊：
    {', '.join(missing_descriptions)}
    
    使用者的原問題：{state['question']}
    
    要求：
    1. 語氣委婉、禮貌。
    2. 不要回答原問題，只要負責把缺少的資訊問出來就好。
    """
    
    response = await llm.ainvoke(prompt)
    answer = response.content.strip()
    
    new_exchange = [
        f"User: {state['question']}",
        f"AI: {answer}"
    ]
    
    return {
        "answer": answer,
        "history": ["ask_missing_slots"],
        "chat_history": new_exchange
    }

async def rewrite_query(state: GraphState):
    print("  [問題改寫] 正在根據歷史紀錄重構完整問題...")
    past_dialogue = "\n".join(state.get("chat_history", []))
    original_question = state["question"]
    
    if not past_dialogue:
        print(f"  [改寫結果] 無歷史紀錄，使用原問題: '{original_question}'")
        return {"standalone_query": original_question, "history": ["rewrite_query"]}
        
    prompt = f"""
    Given the following conversation history and the user's latest question,
    rewrite the user's question to be a standalone query that contains all the necessary context.
    Do not answer the question, just rewrite it.
    If the latest question is already standalone, just output the original question.
    
    [Conversation History]
    {past_dialogue}
    
    [Latest Question]
    {original_question}
    
    Standalone Question:
    """
    
    response = await llm.ainvoke(prompt)
    rewritten_query = response.content.strip()
    print(f"  [改寫結果] 獨立問題 -> '{rewritten_query}'")
    
    return {"standalone_query": rewritten_query, "history": ["rewrite_query"]}

def create_retrieve_node(db_config: dict):
    node_name = db_config["name"]
    db_type = db_config.get("type", "unknown")
    retriever_instance = get_retriever(db_config)

    async def retrieve(state: GraphState):
        search_query = state.get("standalone_query", state["question"])
        print(f"  [檢索中] 正在拿 '{search_query}' 查詢 {node_name} (類型: {db_type})...")
        context = await retriever_instance.aretrieve(search_query)
        return {"context": context, "history": [node_name]}
    
    return retrieve

async def detect_intent(state: GraphState):
    print("  [意圖偵測] 正在分析使用者問題的分類...")
    search_query = state.get("standalone_query", state["question"])
    
    intent_descriptions = "\n".join([
        f"- {intent['name']}: {intent['description']}" 
        for intent in INTENTS_CONFIG
    ])
    intent_names = [intent['name'] for intent in INTENTS_CONFIG]
    
    prompt = f"""
    You are an intent classification assistant.
    Analyze the user's query and classify it into EXACTLY ONE of the following categories:
    
    Categories:
    {intent_descriptions}
    
    User Query: {search_query}
    
    Instructions:
    Output EXACTLY the category name from the list above. Do not output anything else.
    If it does not match any specific category, output "{intent_names[-1]}".
    """
    
    response = await llm.ainvoke(prompt)
    detected_intent = response.content.strip()
    
    if detected_intent not in intent_names:
        detected_intent = intent_names[-1]
        
    print(f"  [分析結果] 判定意圖為 -> '{detected_intent}'")
    return {"intent": detected_intent, "history": ["detect_intent"]}

async def generate_answer(state: GraphState):
    print("  [LLM 生成中] 正在根據檢索到的資料整理最終回覆...")
    past_dialogue = "\n".join(state.get("chat_history", []))
    
    prompt = f"""
    你是一位專業、友善的客服人員。
    請參考【歷史對話紀錄】，並「嚴格根據」以下提供的【參考資料】來回答【使用者最新問題】。
    
    要求：
    1. 語氣要親切自然，就像真人在對話一樣。
    2. 不要加入參考資料以外的虛構資訊。
    3. 如果參考資料內容有點雜亂，請幫忙條理化。

    【歷史對話紀錄】:
    {past_dialogue}

    【參考資料】:
    {state['context']}

    【使用者最新問題】:
    {state['question']}
    """
    
    response = await llm.ainvoke(prompt)
    answer = response.content.strip()
    
    current_slots = state.get("slots", {})
    has_unknown = any(val == "UNKNOWN" for val in current_slots.values())
    
    if has_unknown:
        answer += "\n\n(溫馨提示：由於目前缺少部分資訊，以上提供的是通用的回覆。如果還是無法解決您的問題，請問需要為您轉接真人客服專員嗎？)"
    
    new_exchange = [
        f"User: {state['question']}",
        f"AI: {answer}"
    ]
    
    return {
        "answer": answer, 
        "history": ["generate"],
        "chat_history": new_exchange
    }

async def transfer_to_human(state: GraphState):
    return {"answer": "抱歉，目前查無此資訊，正為您轉接真人客服...", "history": ["human"]}

async def decide_sufficiency(state: GraphState) -> Literal["sufficient", "insufficient"]:
    search_query = state.get("standalone_query", state["question"])
    print(f"  [LLM 思考中...] 判斷資料是否足以回答 '{search_query}'，且是否符合業務範圍")
    
    prompt = f"""
    You are a strict evaluator. Your task is to verify if the Context is suitable to answer the Question.

    [Business Domain]: {SYSTEM_CONFIG.get('domain', '線上書店')}
    [Question]: {search_query}
    [Context]: {state['context']}

    You must evaluate based on these TWO conditions:
    1. DOMAIN: The core subject of BOTH the Question and the Context MUST be strictly about the [Business Domain].
    2. SUFFICIENCY: The Context MUST explicitly contain the answer to the Question.

    Instructions:
    - If the subject matter is outside the [Business Domain], you MUST output "NO".
    - If the Context does not contain the answer, you MUST output "NO".
    - If and ONLY if BOTH conditions are fully met, output "YES".

    Output EXACTLY "YES" or "NO". Do not output any explanations.
    """
    
    response = await llm.ainvoke(prompt)
    content = response.content.strip().upper()
    
    print(f"  [Grader 判斷結果] 模型回傳 -> '{content}'")
    if "查無相關文件" in state["context"]:
        print("  [警告] 檢索結果為空，請確認資料庫內是否有資料！")

    if "YES" in content:
        return "sufficient"
    return "insufficient"