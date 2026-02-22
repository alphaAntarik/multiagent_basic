from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional
from langchain_community.chat_models import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

class AgentState(TypedDict):
    input: str
    output: Optional[str]

def create_graph(tools):
    # 1. Initialize LLM
    llm = ChatOllama(model="llama3", temperature=0)
    
    # 2. Bind the fetched tools to the LLM
    llm_with_tools = llm.bind_tools(tools)

    # --- Nodes ---
    async def tool_agent(state: AgentState):
        messages = [HumanMessage(content=state["input"])]
        response = await llm_with_tools.ainvoke(messages)
        
        # Check if the LLM wants to call a tool
        if response.tool_calls:
            # In a real ReAct agent, you would execute the tool here.
            # For simplicity, we just return the tool call details as output
            tool_call = response.tool_calls[0]
            
            # Find the matching tool implementation
            selected_tool = next((t for t in tools if t.name == tool_call["name"]), None)
            if selected_tool:
                # Execute the tool!
                tool_result = await selected_tool.invoke(tool_call["args"])
                state["output"] = str(tool_result)
            else:
                state["output"] = "Error: Tool not found."
        else:
            state["output"] = response.content
        return state

    def fallback_agent(state: AgentState):
        state["output"] = "Sorry, I cannot solve this."
        return state

    # --- Graph Definition ---
    graph = StateGraph(AgentState)
    graph.add_node("tool_agent", tool_agent)
    graph.add_node("fallback", fallback_agent)
    
    graph.set_entry_point("tool_agent")
    graph.add_edge("tool_agent", END)
    graph.add_edge("fallback", END)

    return graph.compile()