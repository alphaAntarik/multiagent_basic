import os
import json
from contextlib import AsyncExitStack
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_core.tools import StructuredTool
from pydantic import create_model, Field

class MCPClientService:
    def __init__(self):
        self.session = None
        self.exit_stack = AsyncExitStack()

    async def connect(self):
        # 1. Start the server process
        server_params = StdioServerParameters(
            command="uv", 
            args=["run", "mcp_server/server.py"], 
            env=os.environ.copy()
        )
        
        # 2. Keep connection open using the exit stack
        read, write = await self.exit_stack.enter_async_context(stdio_client(server_params))
        self.session = await self.exit_stack.enter_async_context(ClientSession(read, write))
        await self.session.initialize()
        print("✅ Connected to MCP Server")

    async def get_langchain_tools(self):
        if not self.session:
            raise RuntimeError("MCP Client not connected")
            
        result = await self.session.list_tools()
        langchain_tools = []

        for tool_def in result.tools:
            # Create a dedicated wrapper for each tool
            lc_tool = self._create_tool_wrapper(tool_def)
            langchain_tools.append(lc_tool)
            
        return langchain_tools

    def _create_tool_wrapper(self, tool_def):
        tool_name = tool_def.name
        # FIX 1: Ensure description is never empty
        description = tool_def.description or f"Execute {tool_name}"
        
        # FIX 2: Create a dynamic Pydantic model for the arguments.
        # This tells the LLM exactly what arguments (a, b, name) are required.
        fields = {}
        if tool_def.inputSchema and "properties" in tool_def.inputSchema:
            for field_name, field_info in tool_def.inputSchema["properties"].items():
                # We default to treating everything as strings/anys to be safe, 
                # or use the type from schema if simple.
                fields[field_name] = (str, Field(description=field_info.get("description", "")))
        
        # Create the schema model dynamically
        ArgsModel = create_model(f"{tool_name}Args", **fields)

        # The async execution function
        async def wrapper(**kwargs):
            return await self.session.call_tool(tool_name, arguments=kwargs)

        # FIX 3: Use StructuredTool.from_function explicitly
        # This bypasses the decorator issues and allows manual schema assignment
        return StructuredTool.from_function(
            func=None,                # We only have an async implementation
            coroutine=wrapper,        # Pass the async wrapper
            name=tool_name,
            description=description,
            args_schema=ArgsModel     # Inject the argument schema so LLM knows what to send
        )

    async def cleanup(self):
        await self.exit_stack.aclose()
        print("🛑 Disconnected from MCP Server")