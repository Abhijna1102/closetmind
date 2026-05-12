# ClosetMind - Agentic AI Wardrobe Assistant

ClosetMind is a full-stack, multi-agent wardrobe assistant built for a college project demo using Streamlit, FastAPI, SQLite, and the Google Gemini API.

## 1. System Architecture Explanation

ClosetMind is not a simple chatbot. It is a sequential multi-agent system with persistent memory and tool usage.

### Workflow

1. User authenticates in the Streamlit frontend.
2. Frontend sends requests to the FastAPI backend.
3. Wardrobe images and metadata are stored in SQLite-backed models.
4. The image classification module extracts clothing type, color, and style.
5. The orchestrator loads wardrobe memory and weather context.
6. Outfit Planner Agent generates an outfit from the wardrobe.
7. Gap Detection Agent identifies missing pieces.
8. Shopping Suggestion Agent builds Amazon and Myntra links.
9. The final structured response is stored in persistent agent memory.

### Architecture Diagram Description

```text
User
  ->
Frontend (Streamlit UI)
  ->
Backend API (FastAPI)
  ->
Wardrobe Database (SQLite)
  ->
Image Classification Module
  ->
Agent 1: Outfit Planner
  ->
Agent 2: Gap Detection
  ->
Agent 3: Shopping Suggestion
  ->
Response to User
```

## 2. Folder Structure

```text
closetmind/
├── frontend/
│   └── app.py
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── dependencies.py
│   ├── schemas.py
│   ├── auth/
│   │   └── security.py
│   ├── routes/
│   │   ├── auth.py
│   │   ├── wardrobe.py
│   │   └── outfit.py
│   ├── agents/
│   │   ├── outfit_agent.py
│   │   ├── gap_agent.py
│   │   ├── shopping_agent.py
│   │   ├── orchestrator.py
│   │   └── gemini_client.py
│   ├── tools/
│   │   ├── weather_tool.py
│   │   └── shopping_tool.py
│   ├── vision/
│   │   └── image_classifier.py
│   ├── database/
│   │   ├── database.py
│   │   └── models.py
│   └── prompts/
│       └── agent_prompts.py
├── storage/
│   └── uploads/
├── database_schema.sql
├── requirements.txt
└── .env.example
```

## 3. Backend Code

Main implementation files:

- [main.py](/C:/Users/anujn/Documents/New%20project/closetmind/backend/main.py)
- [auth.py](/C:/Users/anujn/Documents/New%20project/closetmind/backend/routes/auth.py)
- [wardrobe.py](/C:/Users/anujn/Documents/New%20project/closetmind/backend/routes/wardrobe.py)
- [outfit.py](/C:/Users/anujn/Documents/New%20project/closetmind/backend/routes/outfit.py)
- [orchestrator.py](/C:/Users/anujn/Documents/New%20project/closetmind/backend/agents/orchestrator.py)

Implemented features:

- JWT-based signup and login
- Wardrobe upload, view, and delete
- Persistent SQLite tables
- Heuristic image classification module
- Sequential agent pipeline with Gemini integration
- Weather tool and shopping link tool
- Persistent agent memory for previous outfit generations

## 4. Frontend Code

Streamlit UI:

- [app.py](/C:/Users/anujn/Documents/New%20project/closetmind/frontend/app.py)

Implemented screens:

- Sign up
- Login
- Upload clothing item
- View wardrobe gallery
- Generate outfit suggestions
- View reasoning, missing items, and shopping links

## 5. Database Schema

Schema file:

- [database_schema.sql](/C:/Users/anujn/Documents/New%20project/closetmind/database_schema.sql)

Required project tables:

- `users(user_id, email, password)`
- `wardrobe_items(item_id, user_id, type, color, style, image_path)`

Supporting memory table:

- `agent_memories(memory_id, user_id, occasion, style_preference, weather_summary, outfit_json)`

## 6. Agent Prompt Designs

Prompt templates:

- [agent_prompts.py](/C:/Users/anujn/Documents/New%20project/closetmind/backend/prompts/agent_prompts.py)

Each prompt includes:

- System instructions
- Input variables
- Strict expected JSON output format

## 7. Sample Outputs

### Summer Outfit

```json
{
  "Suggested Outfit": {
    "Top": "Blue Shirt",
    "Bottom": "Beige Pants",
    "Shoes": "White Sneakers",
    "Accessories": ["Watch"]
  },
  "Reasoning": "Breathable pieces and lighter colors work well for hot weather and a casual summer outing.",
  "Missing Items": [],
  "Shopping Suggestions": []
}
```

### Party Outfit

```json
{
  "Suggested Outfit": {
    "Top": "Black Shirt",
    "Bottom": "Black Jeans",
    "Shoes": null,
    "Accessories": ["Silver Watch"]
  },
  "Reasoning": "Dark coordinated pieces suit a party setting and create a sharper evening look.",
  "Missing Items": ["Shoes"],
  "Shopping Suggestions": [
    {
      "Item name": "Black Chelsea Boots",
      "Amazon": "Generated search link",
      "Myntra": "Generated search link"
    }
  ]
}
```

### Office Outfit

```json
{
  "Suggested Outfit": {
    "Top": "White Formal Shirt",
    "Bottom": "Navy Pants",
    "Shoes": "Brown Loafers",
    "Accessories": ["Leather Belt"]
  },
  "Reasoning": "This combination is polished, weather-aware, and suitable for a professional office environment.",
  "Missing Items": [],
  "Shopping Suggestions": []
}
```

## 8. Setup Instructions

### Install dependencies

```bash
cd closetmind
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

### Configure environment

Add the following to `.env`:

- `GEMINI_API_KEY`
- `OPENWEATHER_API_KEY` (optional)
- `JWT_SECRET_KEY`

### Run backend

```bash
cd closetmind
uvicorn backend.main:app --reload
```

### Run frontend

```bash
cd closetmind
streamlit run frontend/app.py
```

### Demo steps

1. Create an account.
2. Upload a few wardrobe items.
3. Request an outfit for an occasion.
4. Review the reasoning, missing items, and shopping links.

## MVP Notes

- Gemini is used for real agent reasoning when the API key is available.
- The app still runs in fallback mode without Gemini or OpenWeatherMap, which is useful for classroom demos.
- The image classifier is intentionally modular so you can later replace it with CLIP or a custom CNN.
