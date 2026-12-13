# CareerLens AI
**Agentic AI-powered Resume and Career Intelligence Platform**

CareerLens AI is a student-focused career guidance web application. It includes user accounts, a career profile, resume analysis, job-description comparison, personalized learning roadmaps, interview preparation, and a career assistant.

## Technology
- Frontend: HTML, CSS, JavaScript
- Backend: Python, FastAPI
- Database: SQLite
- AI: Google Gemini API (`gemini-3.5-flash-lite`) via `get_granite_response()` *(adapted as a drop-in LLM provider due to IBM Cloud account access limitations)*
- File support: text-based PDF, DOCX, TXT

## 1. Install Python (required for the complete application)
Install Python 3.11 or newer from https://python.org.
During installation on Windows, tick **Add Python to PATH**.

Open a new Command Prompt and check:
```bash
python --version
```

## 2. Open the complete project folder
In VS Code, choose **File → Open Folder** and select the extracted `CareerLens_AI` folder (the folder containing `requirements.txt`). Do not open only `index.html` as the project.

## 3. Start CareerLens AI on Windows
The easiest method is to double-click `Run_CareerLens_Windows.bat` in the project folder. It creates a virtual environment, installs the required packages, and starts the backend server.

When the terminal says the server is running, open:

http://127.0.0.1:8000

Keep the terminal window open while using the website. Press `Ctrl+C` in that window to stop it.

### Manual start (optional)
Open a terminal in the project root (the folder containing `requirements.txt`):
```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --reload
```
Then open http://127.0.0.1:8000.

## 4. Configure the AI API Key
1. Obtain a free API key from Google AI Studio (`https://google.com`).
2. Create a `backend/.env` file (based on `backend/.env.example`).
3. Add your credentials:
   ```env
   GEMINI_API_KEY=your_api_key_here
   SESSION_SECRET=your_random_secret_here
   ```
4. Keep the API key private. Never paste it into frontend JavaScript or commit `.env` to GitHub.

## 5. Check the application
After starting the application, these helpful pages are available:
- Website: http://127.0.0.1:8000
- API health check: http://127.0.0
- Interactive API docs: http://127.0.0

## Important
- AI features require a valid `GEMINI_API_KEY` configured in `backend/.env` (or environment variables on your hosting platform).
- Without valid credentials, AI endpoints intentionally show a configuration error rather than returning fabricated responses.
- SQLite stores account, profile, and activity data locally on the server.
- Resume text is processed by the configured AI model during analysis. Do not upload sensitive personal documents.
- This project provides career guidance and does not fetch live job vacancies or guarantee hiring outcomes.
