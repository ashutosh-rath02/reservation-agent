# GoodFoods Reservation System

An AI-powered restaurant reservation system built with FastAPI, Streamlit, LangChain, and Google Gemini. Features chain-of-thought reasoning to show the AI's thinking process.

## Features

- 🍽️ **Restaurant Discovery**: Find restaurants by location, cuisine, party size, and preferences
- 📅 **Reservation Management**: Create, modify, and cancel reservations
- 🧠 **Chain-of-Thought Reasoning**: See the AI's thinking process with [THINKING] tags
- 💬 **Conversational Interface**: Natural language chat interface
- 🔧 **Tool Calling**: LLM uses tools to interact with the database

## Architecture

```
app/
├── api/           # FastAPI routes and endpoints
│   ├── app.py     # FastAPI application setup
│   └── routes.py  # API route handlers
├── core/          # Core functionality
│   ├── agent.py   # LangChain agent creation
│   ├── llm.py     # LLM initialization
│   ├── memory.py  # Conversation memory management
│   ├── prompts.py # Prompt loading
│   ├── reasoning.py # Chain-of-thought extraction
│   └── tools.py   # Tool utilities
├── models/        # Database models
│   ├── database.py # DB configuration
│   └── schema.py  # SQLAlchemy models
├── services/      # Business logic
│   └── chat_service.py # Chat orchestration
├── tools/         # Tool implementations
│   ├── availability.py
│   ├── langchain_tools.py
│   ├── recommend.py
│   ├── reservation.py
│   └── notify.py
└── utils/         # Utilities
    └── seed.py    # Database seeding
frontend/          # Streamlit UI
│   └── app.py     # Main Streamlit application
prompts/           # System prompts
│   └── system_prompt.txt
```

## Prerequisites

- Python 3.11+
- Google Gemini API key
- (Optional) Docker for PostgreSQL

## Installation

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd sudoku-app
   ```

2. **Create virtual environment**

   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   python install.py
   ```

   Or manually:

   ```bash
   pip install --upgrade pip
   pip install --only-binary :all: numpy
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   Create a `.env` file:

   ```env
   GOOGLE_API_KEY=your_gemini_api_key_here
   LLM_MODEL=gemini-2.5-flash
   LLM_TEMPERATURE=0.1
   DATABASE_URL=sqlite:///./reservations.db
   ```

5. **Seed the database**
   ```bash
   python seed.py
   ```

## Running the Application

### Option 1: Run Both Services (Recommended)

**Windows:**

```bash
# Terminal 1 - Start API
python main.py

# Terminal 2 - Start Frontend
python run_frontend.py
```

**Linux/Mac:**

```bash
# Terminal 1 - Start API
python main.py

# Terminal 2 - Start Frontend
python run_frontend.py
```

### Option 2: Run Separately

**Start API server:**

```bash
python main.py
```

API will be available at `http://localhost:8000`

**Start Streamlit frontend:**

```bash
python -m streamlit run frontend/app.py
```

Frontend will be available at `http://localhost:8501`

## Using Docker (Optional)

If you prefer PostgreSQL:

1. **Start PostgreSQL**

   ```bash
   docker-compose up -d postgres
   ```

2. **Update .env**

   ```env
   DATABASE_URL=postgresql://goodfoods:goodfoods123@localhost:5432/reservations
   ```

3. **Seed database**
   ```bash
   python seed.py
   ```

## Usage

1. Open the Streamlit app at `http://localhost:8501`
2. Start chatting! Try:

   - "Find Italian restaurants for 2 people in New York"
   - "Book a table at Restaurant 1 for 4 people tomorrow at 7pm"
   - "Show me Mexican restaurants near Central Park"

3. **View Thinking Process**: The AI's reasoning is shown in the "🧠 Thinking Process" expander above each response.

## Project Structure

```
.
├── app/
│   ├── api/              # FastAPI routes
│   │   ├── app.py        # FastAPI app setup
│   │   └── routes.py     # API endpoints
│   ├── core/             # Core functionality
│   │   ├── agent.py      # LangChain agent creation
│   │   ├── llm.py        # LLM initialization
│   │   ├── memory.py     # Conversation memory
│   │   ├── prompts.py    # Prompt management
│   │   ├── reasoning.py  # Reasoning extraction
│   │   └── tools.py      # Tool utilities
│   ├── models/           # Database models
│   │   ├── database.py   # DB configuration
│   │   └── schema.py     # SQLAlchemy models
│   ├── services/         # Business logic
│   │   └── chat_service.py
│   ├── tools/            # Tool implementations
│   │   ├── availability.py
│   │   ├── langchain_tools.py
│   │   ├── recommend.py
│   │   ├── reservation.py
│   │   └── notify.py
│   └── utils/            # Utilities
│       └── seed.py       # Database seeding
├── frontend/
│   └── app.py            # Streamlit UI
├── prompts/
│   └── system_prompt.txt # System prompt with [THINKING] tags
├── main.py               # API entry point
├── run_frontend.py       # Frontend entry point
├── seed.py               # Seed database
├── requirements.txt      # Dependencies
└── README.md            # This file
```

## API Endpoints

- `POST /chat` - Main chat endpoint
- `GET /health` - Health check
- `GET /sessions/{session_id}/history` - Get conversation history
- `DELETE /sessions/{session_id}` - Clear session

## Chain-of-Thought Reasoning

The system uses explicit `[THINKING]...[/THINKING]` tags in the system prompt to encourage the LLM to show its reasoning. The reasoning is automatically extracted and displayed in the UI.

## Troubleshooting

**Issue: Module not found errors**

- Make sure virtual environment is activated
- Run `pip install -r requirements.txt`

**Issue: API connection error**

- Ensure the API server is running on port 8000
- Check `http://localhost:8000/health`

**Issue: Database errors**

- Run `python seed.py` to initialize the database
- Check DATABASE_URL in `.env`

**Issue: NumPy compilation errors**

- The install process handles this automatically
- If issues persist, install numpy first: `pip install --only-binary :all: numpy`

## License

MIT
