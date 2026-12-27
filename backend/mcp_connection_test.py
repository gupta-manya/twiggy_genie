
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():

    server_file = Path(__file__).parent / "mcp_server.py"

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(server_file)]
    )

    print("Connecting to Twiggy Genie MCP server...")

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            result = await session.list_tools()

            print("\nConnected successfully!")
            print(f"\nTotal tools discovered: {len(result.tools)}")

            print("\nAvailable tools:")

            for tool in result.tools:
                print(f"- {tool.name}: {tool.description}")

    print("\nMCP connection test completed.")


if __name__ == "__main__":
    asyncio.run(main())
