# Twiggy Genie

Twiggy Genie is an AI-powered food discovery and ordering assistant.
Users can describe what they want in natural language, and the assistant
uses tools exposed through the Model Context Protocol (MCP) to search
restaurants and dishes, inspect menus, manage a cart, and prepare an
order preview.

## Features

-   Conversational food discovery powered by an OpenRouter-hosted
    language model.
-   MCP tool integration for restaurant search, dish search, menu
    retrieval, and cart operations.
-   Dietary preference, allergen, city, and budget-aware discovery.
-   Cart management and order preview/confirmation workflow.
-   React + Vite chat interface.
-   FastAPI backend for food data, authentication, cart, and order APIs.

## Tech stack

  Layer              Technology
  ------------------ --------------------------------------------------------
  Frontend           React, Vite, JavaScript, CSS
  Application API    Python, FastAPI
  AI model access    OpenRouter, OpenAI-compatible Python SDK
  Tool integration   Model Context Protocol (MCP)
  Data               Local JSON/CSV dataset and in-memory application state

## Project structure

``` text
twiggy-genie/
├── backend/
│   ├── main.py                 # FastAPI application and REST endpoints
│   ├── mcp_server.py           # MCP server exposing food-ordering tools
│   ├── chat_api.py             # Chat API connecting the LLM to MCP tools
│   ├── openrouter_mcp_client.py
│   └── .venv/
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.css
│   └── package.json
└── data/                       # Restaurant and dish dataset
```

## Prerequisites

-   Python and `uv` (or a Python environment with the backend
    dependencies installed)
-   Node.js and npm
-   An OpenRouter API key

## Setup

### 1. Start the main backend

Open a PowerShell terminal:

``` powershell
cd C:\Users\vikas\twiggy-genie\backend
.\.venv\Scripts\Activate.ps1
uvicorn main:app --reload --port 8000
```

### 2. Create a user token

With the main backend running, open another PowerShell terminal:

``` powershell
$profile = @{
    diet = "veg"
    allergens = @()
    city = "Bengaluru"
    budget = 500
} | ConvertTo-Json

$auth = Invoke-RestMethod -Method POST `
    -Uri "http://127.0.0.1:8000/api/eval/token" `
    -ContentType "application/json" `
    -Body $profile

$env:TWIGGY_USER_TOKEN = $auth.access_token
```

Change the profile values to match the test user.

### 3. Configure and start the chat API

In the same terminal, set your OpenRouter key and start the chat API:

``` powershell
$env:OPENROUTER_API_KEY = "YOUR_OPENROUTER_API_KEY"
uvicorn chat_api:app --reload --port 8001
```

Keep both environment variables set in this terminal while the chat API
is running. Do not commit API keys or user tokens to source control.

### 4. Start the frontend

Open a third terminal:

``` powershell
cd C:\Users\vikas\twiggy-genie\frontend
npm install
npm run dev
```

Open the local URL printed by Vite (usually `http://localhost:5173`).

## Useful local URLs

-   Frontend: `http://localhost:5173`
-   Main API documentation: `http://127.0.0.1:8000/docs`
-   Chat API documentation: `http://127.0.0.1:8001/docs`
-   Chat API health check: `http://127.0.0.1:8001/health`

## Example prompts

-   `Find vegetarian dishes in Bengaluru under 500 rupees.`
-   `Show South Indian restaurants in Bengaluru.`
-   `Show my cart.`
-   `Preview my order.`

## Data and persistence

The restaurant and dish catalogue is loaded from local project data
files. The current prototype does not use an external database: cart,
user-session, and order-related state is held in application memory and
may be reset when the backend restarts. Persistent database storage is a
potential future improvement.

## Current scope and safety

Twiggy Genie can search and prepare a cart/order preview through its
tools. Review the preview and confirmation details carefully. Do not
treat a generated preview as proof that an order has been placed.

## Future improvements

-   Add persistent storage for users, carts, and orders.
-   Add automated tests for REST endpoints and MCP tool workflows.
-   Improve error handling, loading states, and conversation history
    persistence.
-   Add deployment configuration and production secret management.
