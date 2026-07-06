import logging
from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from app.llm.openai_service import OpenAIService

logger = logging.getLogger("voice_bot")

class GraphState(TypedDict):
    session_id: str
    workflow: str
    chat_history: List[dict]
    last_user_transcript: str
    assistant_reply: str
    conversation_status: str
    qualification_result: Optional[str]
    transfer_to_agent: bool
    reason: Optional[str]

def conversation_node(state: GraphState) -> GraphState:
    """Adds the latest user message to the chat history if it isn't empty."""
    if not state.get("chat_history"):
        return state
    
    transcript = state.get("last_user_transcript", "").strip()
    if transcript:
        # Avoid duplicate messages in history
        if not state["chat_history"] or state["chat_history"][-1].get("text") != transcript:
            state["chat_history"].append({"role": "user", "text": transcript})
    return state

def llm_node(state: GraphState) -> GraphState:
    """Queries OpenAI for the next response, updating the session state."""
    workflow = state["workflow"]
    chat_history = state.get("chat_history", [])
    
    # Get conversational reply and structured JSON parameters
    assistant_reply, response_json = OpenAIService.generate_conversational_response(
        workflow=workflow,
        chat_history=chat_history
    )
    
    state["assistant_reply"] = assistant_reply
    state["conversation_status"] = response_json.get("conversation_status", "ACTIVE").upper()
    state["qualification_result"] = response_json.get("qualification_result")
    state["transfer_to_agent"] = response_json.get("transfer_to_agent", False)
    state["reason"] = response_json.get("reason")
    
    state["chat_history"].append({"role": "assistant", "text": assistant_reply})
    return state

def end_conversation_node(state: GraphState) -> GraphState:
    """Sets the session status to completed."""
    state["conversation_status"] = "COMPLETED"
    return state

def continue_routing(state: GraphState) -> str:
    """Routes the graph to the end node or terminates depending on status."""
    if state.get("conversation_status") == "COMPLETED":
        return "end_conversation"
    return END

# Define the state graph
workflow_graph = StateGraph(GraphState)

# Set up nodes
workflow_graph.add_node("conversation", conversation_node)
workflow_graph.add_node("llm", llm_node)
workflow_graph.add_node("end_conversation", end_conversation_node)

# Entry point
workflow_graph.set_entry_point("conversation")

# Flow edges
workflow_graph.add_edge("conversation", "llm")
workflow_graph.add_conditional_edges(
    "llm",
    continue_routing,
    {
        "end_conversation": "end_conversation",
        END: END
    }
)
workflow_graph.add_edge("end_conversation", END)

# Compile
app_graph = workflow_graph.compile()
