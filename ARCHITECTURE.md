# Twiggy Genie --- Architecture

## 1. Overview

Twiggy Genie is a conversational food discovery and ordering prototype.
A user sends a natural-language request through the React interface. The
chat API sends the conversation to an OpenRouter model and exposes
selected food-ordering capabilities as MCP tools. When the model
requests a tool, the chat API invokes that tool through the MCP server.
The MCP server calls the main FastAPI application, which applies the
user's profile and performs the relevant operation using the local
dataset and application state.

## 2. High-level component diagram

``` text
┌──────────────────────────────┐
│        React + Vite UI       │
│   Chat messages and input    │
└──────────────┬───────────────┘
               │ POST /api/chat
               ▼
┌──────────────────────────────┐
│       Chat API (FastAPI)     │
│  Conversation + LLM control  │
└──────────┬───────────┬───────┘
           │           │
           │           │ OpenAI-compatible API
           │           ▼
           │   ┌──────────────────────┐
           │   │ OpenRouter LLM       │
           │   │ Tool-call decisions  │
           │   └──────────────────────┘
           │
           │ MCP over stdio
           ▼
┌──────────────────────────────┐
│          MCP Server          │
│  Food discovery/order tools  │
└──────────────┬───────────────┘
               │ HTTP + user token
               ▼
┌──────────────────────────────┐
│      Main FastAPI API        │
│ Auth, catalogue, cart, order │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│ Local JSON/CSV data +        │
│ in-memory application state  │
└──────────────────────────────┘
```

## 3. Components

### Frontend

-   Built with React and Vite.
-   Presents the chat interface, suggested prompts, message history, and
    response states.
-   Sends the user's message and conversation history to
    `POST /api/chat` on the chat API.
-   Displays the assistant's returned reply.

### Chat API (`backend/chat_api.py`)

-   Exposes the chat endpoint used by the frontend.
-   Creates an OpenRouter client using the configured API key.
-   Starts/connects to the MCP server over standard input/output.
-   Retrieves the MCP tool list and converts the supported tools into
    the model's function-tool format.
-   Sends the conversation and available tools to the model.
-   Executes requested, allowlisted MCP tools and returns their results
    to the model.
-   Returns the final assistant response to the frontend.

### MCP server (`backend/mcp_server.py`)

Exposes food-related capabilities to the model, including tools for:

-   Searching restaurants.
-   Searching dishes.
-   Retrieving a restaurant menu.
-   Adding items to the cart.
-   Viewing the cart.
-   Previewing an order.
-   Removing cart items.
-   Confirming or tracking an order, where enabled by the current tool
    configuration.

The MCP server forwards requests to the main API and supplies the user's
bearer token.

### Main API (`backend/main.py`)

-   Implements the REST API using FastAPI.
-   Provides user/evaluation token generation.
-   Serves restaurant and dish catalogue data.
-   Handles cart operations and order-related workflows.
-   Validates requests and user authorization.

### Data and state

-   Restaurant and dish catalogue information is stored in local data
    files (JSON/CSV).
-   The current prototype uses in-memory state for runtime
    user/cart/order information.
-   No external database is currently configured; in-memory state is not
    durable across backend restarts.

## 4. Request lifecycle

1.  The user enters a request in the React chat interface.
2.  The frontend sends the message and recent conversation history to
    the chat API.
3.  The chat API builds the model conversation and obtains the available
    MCP tools.
4.  The model either responds directly or requests one or more tool
    calls.
5.  For a tool call, the chat API invokes the corresponding MCP server
    tool.
6.  The MCP server calls the relevant main API endpoint with the user's
    token.
7.  The main API validates the request, accesses catalogue data or
    updates application state, and returns a result.
8.  The tool result is added to the conversation and sent back to the
    model.
9.  The model generates a natural-language response, which the chat API
    returns to the frontend.

## 5. Authentication and configuration

The main API issues a user access token based on a profile containing
fields such as diet, allergens, city, and budget. The token is supplied
to the MCP server through the `TWIGGY_USER_TOKEN` environment variable.
The chat API uses `OPENROUTER_API_KEY` to authenticate with OpenRouter.

Both values should be configured as environment variables in the
terminal/process that starts the chat API. Secrets must not be committed
to the repository or exposed in client-side code.

## 6. Local development ports

  Service                   Default port
  ----------------------- --------------
  React + Vite frontend             5173
  Main FastAPI backend              8000
  Chat API                          8001

The MCP server is launched as a child process and communicates with the
chat API over stdio; it does not need a separate browser-facing port.

## 7. Current limitations

-   No external database or durable persistence is configured.
-   In-memory state can be lost when the backend restarts.
-   The current setup is intended for local development and
    demonstration, not production deployment.
-   API keys and user tokens must be managed securely through
    environment variables.
-   Order placement should only be considered complete when the backend
    explicitly confirms it; a search result or preview is not a placed
    order.

## 8. Potential next steps

-   Introduce a persistent database for users, carts, and orders.
-   Add automated tests for API routes, MCP tools, and end-to-end chat
    flows.
-   Add structured logging, retries, and clearer tool error handling.
-   Add production CORS, deployment, and secret-management
    configuration.
