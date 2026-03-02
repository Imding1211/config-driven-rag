from langgraph.graph import StateGraph, START, END
from core.config import DB_CONFIG, INTENTS_CONFIG, MEMORY_CONFIG, REQUIRED_SLOTS
from graph.state import GraphState
from memory import get_checkpointer  
from graph.nodes import (
    create_retrieve_node, detect_intent, generate_answer, 
    transfer_to_human, decide_sufficiency, rewrite_query,
    extract_slots, ask_missing_slots
)
def build_graph():
    workflow = StateGraph(GraphState)

    workflow.add_node("rewrite_query", rewrite_query)
    workflow.add_node("extract_slots", extract_slots)
    workflow.add_node("ask_missing_slots", ask_missing_slots)
    workflow.add_node("detect_intent", detect_intent)
    workflow.add_node("generate", generate_answer)
    workflow.add_node("human", transfer_to_human)

    for db in DB_CONFIG:
        workflow.add_node(db["name"], create_retrieve_node(db))

    if DB_CONFIG and INTENTS_CONFIG:
        workflow.add_edge(START, "rewrite_query")
        workflow.add_edge("rewrite_query", "extract_slots")

        def check_slots_complete(state: GraphState):
            current_slots = state.get("slots", {})
            
            for key in REQUIRED_SLOTS.keys():
                val = current_slots.get(key)
                if not val:  
                    return "incomplete"
                    
            return "complete"
            
        workflow.add_conditional_edges(
            "extract_slots",
            check_slots_complete,
            {"complete": "detect_intent", "incomplete": "ask_missing_slots"}
        )

        workflow.add_edge("ask_missing_slots", END)

        intent_mapping = {
            intent["name"]: intent["target"] 
            for intent in INTENTS_CONFIG
        }
        
        def route_by_intent(state: GraphState):
            return state["intent"]
            
        workflow.add_conditional_edges(
            "detect_intent",
            route_by_intent,
            intent_mapping
        )

        for i in range(len(DB_CONFIG)):
            current_db = DB_CONFIG[i]["name"]
            next_step = DB_CONFIG[i+1]["name"] if i + 1 < len(DB_CONFIG) else "human"
            
            workflow.add_conditional_edges(
                current_db,
                decide_sufficiency,
                {"sufficient": "generate", "insufficient": next_step}
            )
    else:
        workflow.add_edge(START, "human")

    workflow.add_edge("generate", END)
    workflow.add_edge("human", END)

    memory = get_checkpointer(MEMORY_CONFIG)

    return workflow.compile(checkpointer=memory)

app = build_graph()