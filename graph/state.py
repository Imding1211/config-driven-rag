import operator
from typing import Annotated, TypedDict

class GraphState(TypedDict):
    question: str
    standalone_query: str
    context: str
    answer: str
    intent: str
    slots: dict
    history: Annotated[list, operator.add]
    chat_history: Annotated[list, operator.add]