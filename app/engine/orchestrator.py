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
    """Appends user transcript to chat history if it is not the first turn."""
    if not state.get("chat_history"):
        return state
    
    transcript = state.get("last_user_transcript", "").strip()
    if transcript:
        # Avoid appending duplicates if already present
        if not state["chat_history"] or state["chat_history"][-1].get("text") != transcript:
            state["chat_history"].append({"role": "user", "text": transcript})
    return state

def llm_node(state: GraphState) -> GraphState:
    """Calls OpenAI model to get the next natural response and updates state fields."""
    workflow = state["workflow"]
    chat_history = state.get("chat_history", [])
    
    # Call service to get reply and parsed JSON structure
    assistant_reply, response_json = OpenAIService.generate_conversational_response(
        workflow=workflow,
        chat_history=chat_history
    )
    
    state["assistant_reply"] = assistant_reply
    state["conversation_status"] = response_json.get("conversation_status", "ACTIVE").upper()
    state["qualification_result"] = response_json.get("qualification_result")
    state["transfer_to_agent"] = response_json.get("transfer_to_agent", False)
    state["reason"] = response_json.get("reason")
    
    # Append assistant reply to history
    state["chat_history"].append({"role": "assistant", "text": assistant_reply})
    return state

def end_conversation_node(state: GraphState) -> GraphState:
    """Mark the session as completed."""
    state["conversation_status"] = "COMPLETED"
    return state

def continue_routing(state: GraphState) -> str:
    """Decides whether to continue the conversation or end it."""
    if state.get("conversation_status") == "COMPLETED":
        return "end_conversation"
    return END

# Build the LangGraph workflow
workflow_graph = StateGraph(GraphState)

# Add nodes
workflow_graph.add_node("conversation", conversation_node)
workflow_graph.add_node("llm", llm_node)
workflow_graph.add_node("end_conversation", end_conversation_node)

# Set entry point
workflow_graph.set_entry_point("conversation")

# Define edges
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

# Compile graph
app_graph = workflow_graph.compile()
