# LangGraph Chatbot

## Backend (FastAPI)

From the project root:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# create a .env file in the project root with your settings (e.g. OPENAI_API_KEY)

uvicorn app.main:app --reload --port 8000
```

The API runs at http://localhost:8000.

## Frontend (React + Vite)

In a second terminal:

```bash
cd frontend
cp .env.example .env   # VITE_API_URL=http://localhost:8000
npm install
npm run dev
```

The app runs at http://localhost:5173.
