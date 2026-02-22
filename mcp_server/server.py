from mcp.server.fastmcp import FastMCP

mcp = FastMCP("utility-server")

@mcp.tool()
def say_hello(name: str = "there") -> str:
    return f"Hello {name}!"

@mcp.tool()
def say_goodbye() -> str:
    return "Goodbye, have a great day!"

@mcp.tool()
def dot_product(a: float, b: float) -> float:
    return a * b

@mcp.tool()
def sum_numbers(a: float, b: float) -> float:
    return a + b

if __name__ == "__main__":
    mcp.run(transport="stdio")
