from north_mcp_python_sdk import NorthMCPServer

mcp = NorthMCPServer(name="CalculatorServer", host="0.0.0.0", port=3001, debug=False, server_secret="your_secret")

@mcp.tool(name="simple_calculator", description="Simple calculator: add, subtract, multiply, divide")
def calculate(a: float, b: float, op: str) -> float:
    """Perform basic arithmetic between two numbers.

    Args:
        a (float): First number.
        b (float): Second number.
        op (str): Operation type, one of ['add', 'subtract', 'multiply', 'divide'].

    Returns:
        float: The result of the arithmetic operation.

    Raises:
        ValueError: If division by zero is attempted or if an unsupported operation is provided.
    """
    
    if op == "add":
        return a + b
    elif op == "subtract":
        return a - b
    elif op == "multiply":
        return a * b
    elif op == "divide":
        if b == 0:
            raise ValueError("Division by zero is not allowed.")
        return a / b
    else:
        raise ValueError(f"Unsupported operation: {op}")

if __name__ == "__main__":
    print("Starting Basic Calculator - MCP Server...")
    print("Server will be available on port 3001")
    mcp.run(transport="streamable-http")
