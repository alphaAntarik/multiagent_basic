from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel

from client.mcp_client import MCPClientService
from client.graph import create_graph
app = FastAPI(title="MCP Host App")
# Global service instance
mcp_service = MCPClientService()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    await mcp_service.connect()
    
    # Fetch tools and build the graph dynamically
    tools = await mcp_service.get_langchain_tools()
    app.state.agent = create_graph(tools)
    
    yield
    
    # --- Shutdown ---
    await mcp_service.cleanup()

api = FastAPI(title="MCP Host App", lifespan=lifespan)

class Query(BaseModel):
    message: str

@api.post("/chat")
async def chat(q: Query):
    # Use the agent stored in app.state
    result = await app.state.agent.ainvoke({"input": q.message})
    return {"response": result["output"]}