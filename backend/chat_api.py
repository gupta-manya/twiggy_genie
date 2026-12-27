from openai import NOT_GIVEN
from typing import Any
import os
import json
import sys
from pathlib import Path
from typing import Any


from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from openai import AsyncOpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

app = FastAPI(title="Twiggy Genie Chat API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).parent
SERVER_FILE = BASE_DIR / "mcp_server.py"

client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"

SYSTEM_PROMPT = """
You are Twiggy Genie, an AI food ordering assistant.

Help users:
- Discover restaurants and dishes.
- Search by city, cuisine, dietary preference and budget.
- View menus.
- Add and remove cart items.
- View their cart and preview orders.

Use the available MCP tools to perform these actions.
Respect dietary preferences, allergens and budgets.
The backend is the source of truth.
Never invent restaurant or dish details.
Always show an order preview before asking the user to proceed.
Never claim an order has been placed unless the backend confirms it.
Do not place or cancel orders in this demo.
Be friendly, concise and helpful.
"""

ALLOWED_TOOLS = {
    "search_restaurants",
    "search_dishes",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "remove_from_cart",
    "confirm_order",
    "track_order",
}


class ChatRequest(BaseModel):
    message: str
    history: list[dict[str, str]] = Field(default_factory=list)


def make_openai_tools(mcp_tools):
    result = []

    for tool in mcp_tools:
        if tool.name not in ALLOWED_TOOLS:
            continue

        schema = getattr(tool, "inputSchema", None)

        if schema is None:
            schema = getattr(tool, "input_schema", None)

        if schema is None:
            schema = {
                "type": "object",
                "properties": {}
            }

        result.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or tool.name,
                "parameters": schema,
            }
        })

    return result


def extract_tool_result(result: Any) -> str:
    parts = []

    for item in getattr(result, "content", []):
        item_text = getattr(item, "text", None)

        if item_text:
            parts.append(item_text)
        else:
            parts.append(str(item))

    if parts:
        return "\n".join(parts)

    try:
        return json.dumps(
            result.model_dump(mode="json"),
            default=str
        )
    except Exception:
        return str(result)


def get_tool_call_data(tool_call):
    """
    Convert SDK tool call objects to a normal dictionary.
    This avoids Pylance errors with custom tool-call types.
    """
    if hasattr(tool_call, "model_dump"):
        data = tool_call.model_dump(exclude_none=True)
    elif isinstance(tool_call, dict):
        data = tool_call
    else:
        data = {}

    function_data = data.get("function", {})

    if not isinstance(function_data, dict):
        function_data = {}

    return {
        "id": data.get("id"),
        "name": function_data.get("name"),
        "arguments": function_data.get("arguments", "{}"),
    }


@app.get("/")
def home():
    return {
        "message": "Twiggy Genie Chat API is running!"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/chat")
async def chat(request: ChatRequest):

    if not os.getenv("OPENROUTER_API_KEY"):
        raise HTTPException(
            status_code=500,
            detail="OpenRouter API key is missing."
        )

    if not request.message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    token = os.getenv("TWIGGY_USER_TOKEN")

    if not token:
        raise HTTPException(
            status_code=500,
            detail="User token is missing."
        )

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_FILE)],
        env={
            **os.environ,
            "TWIGGY_USER_TOKEN": token,
        },
    )

    messages: list[Any] = [
    {"role": "system", "content": SYSTEM_PROMPT}
    ]

    for item in request.history[-10:]:
        if (
            item.get("role") in {"user", "assistant"}
            and item.get("content")
        ):
            messages.append({
                "role": item["role"],
                "content": item["content"][:4000],
            })

    messages.append({
        "role": "user",
        "content": request.message
    })

    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:

                await session.initialize()

                available = await session.list_tools()
                tools = make_openai_tools(available.tools)

                for _ in range(6):

                   if tools:
                    response = await client.chat.completions.create(
                        model=MODEL,
                        messages=messages,
                        tools=tools,
                        tool_choice="auto",
                    )
                else:
                    response = await client.chat.completions.create(
                        model=MODEL,
                        messages=messages,
                    )

                    assistant_message = response.choices[0].message
                    print("\n========== OPENROUTER DEBUG ==========")
                    print("CONTENT:", assistant_message.content)
                    print("TOOL CALLS:", assistant_message.tool_calls)
                    print("======================================\n")

                    if not assistant_message.tool_calls:
                        return {
                            "reply": assistant_message.content
                            or "Sorry, I couldn't generate a response."
                        }

                    messages.append(
                        assistant_message.model_dump(exclude_none=True)
                    )

                    for tool_call in assistant_message.tool_calls:

                        call_data = get_tool_call_data(tool_call)

                        tool_id = call_data["id"]
                        name = call_data["name"]

                        if not name or not tool_id:
                            continue

                        if name not in ALLOWED_TOOLS:
                            output = (
                                "This action is not available in the demo."
                            )

                        else:
                            try:
                                arguments = json.loads(
                                    call_data["arguments"] or "{}"
                                )

                                tool_result = await session.call_tool(
                                    name,
                                    arguments
                                )

                                output = extract_tool_result(tool_result)

                            except Exception as error:
                                output = json.dumps({
                                    "error": str(error)
                                })

                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_id,
                            "content": output,
                        })

                return {
                    "reply": (
                        "I reached the action limit. "
                        "Please try a simpler request."
                    )
                }

    except Exception as error:
        print("CHAT API ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Chat request failed. Check the backend terminal."
        )
