# StateGraph construction & compilation

from langgraph.graph import StateGraph, END, START

from app.agent.state import ChatState
from app.agent.nodes import chat_node
from app.agent.tools.registry import guarded_tool_node
from app.agent.summarizer import summarize_node, route_after_chat, route_after_output_guard
from app.agent.guard import input_guard_node, route_after_input_guard, output_guard_node

def get_graph(checkpointer):
    graph = StateGraph(ChatState)

    graph.add_node("input_guard", input_guard_node)
    graph.add_node("chat_node", chat_node)
    graph.add_node("tools", guarded_tool_node)
    graph.add_node("summarize", summarize_node)
    graph.add_node("output_guard", output_guard_node)

    graph.add_edge(START, "input_guard")
    graph.add_conditional_edges("input_guard", route_after_input_guard, ["chat_node", END])
    graph.add_conditional_edges("chat_node", route_after_chat, ["tools", "output_guard"])
    graph.add_conditional_edges("output_guard", route_after_output_guard, ["summarize",END] )
    graph.add_edge("tools","chat_node")
    graph.add_edge("summarize", END)

    
    chatbot = graph.compile(checkpointer=checkpointer)
    return chatbot