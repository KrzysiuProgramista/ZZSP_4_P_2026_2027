# Automotive Service Management System

## Setup & Running Locally

1. **Create and seed the SQLite database:**
   ```bash
   sqlite3 workshop.db < database/schema.sql
   sqlite3 workshop.db < database/seed.sql
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run unit tests:**
   ```bash
   python -m unittest discover -v
   ```

4. **Start the FastAPI server:**
   ```bash
   uvicorn main:app --reload
   ```
   Open interactive API docs at: `http://127.0.0.1:8000/docs`
