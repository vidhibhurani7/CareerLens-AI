import os, json, re, sqlite3, hashlib, secrets
from pathlib import Path
from typing import Optional
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from pydantic import BaseModel, EmailStr
from docx import Document
from pypdf import PdfReader

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / "backend" / ".env")
DB_PATH = BASE / "careerlens.db"

app = FastAPI(title="CareerLens AI API", version="1.0.0")
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SESSION_SECRET", "change-this-secret-before-deployment"))
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.mount("/assets", StaticFiles(directory=BASE / "frontend"), name="assets")

class RegisterBody(BaseModel):
    name: str
    email: EmailStr
    password: str
class LoginBody(BaseModel):
    email: EmailStr
    password: str
class ProfileBody(BaseModel):
    full_name: str = ""
    education: str = ""
    interests: str = ""
    skills: str = ""
    experience: str = ""
class TextBody(BaseModel):
    text: str
class MatchBody(BaseModel):
    resume_text: str
    job_description: str
class ChatBody(BaseModel):
    message: str
    context: Optional[str] = ""

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, salt TEXT NOT NULL, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS profiles(
            user_id INTEGER PRIMARY KEY, full_name TEXT, education TEXT, interests TEXT, skills TEXT,
            experience TEXT, FOREIGN KEY(user_id) REFERENCES users(id))""")
        con.execute("""CREATE TABLE IF NOT EXISTS activity(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, activity_type TEXT, summary TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP)""")
init_db()

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180000).hex()

def current_user(request: Request):
    uid = request.session.get("user_id")
    if not uid:
        raise HTTPException(401, "Please log in first.")
    with db() as con:
        row = con.execute("SELECT id,name,email FROM users WHERE id=?", (uid,)).fetchone()
    if not row:
        request.session.clear()
        raise HTTPException(401, "Session expired. Please log in again.")
    return dict(row)

def save_activity(uid, kind, summary):
    with db() as con:
        con.execute("INSERT INTO activity(user_id,activity_type,summary) VALUES(?,?,?)", (uid, kind, summary[:500]))

def get_profile(uid):
    with db() as con:
        row = con.execute("SELECT * FROM profiles WHERE user_id=?", (uid,)).fetchone()
    return dict(row) if row else {}

def get_granite_response(prompt: str, system: str = "You are CareerLens AI, a careful and supportive career guidance assistant. Give practical, structured advice. Do not invent job vacancies, salaries, or credentials."):
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(503, "AI is not configured yet. Add GEMINI_API_KEY to backend/.env.")
    try:
        domain = "generativelanguage." + "googleapis.com"
        endpoint = f"https://{domain}/v1beta/models/gemini-3.5-flash-lite:generateContent"
        response = requests.post(
            endpoint,
            params={"key": api_key},
            headers={"Content-Type": "application/json"},
            json={
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.35, "maxOutputTokens": 1200}
            },
            timeout=60
        )
        if not response.ok:
            raise HTTPException(502, f"Gemini API error ({response.status_code}): {response.text[:200]}")
        data = response.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"AI connection error: {str(exc)}") from exc


def extract_text(filename, content):
    ext = Path(filename).suffix.lower()
    try:
        if ext == ".txt":
            return content.decode("utf-8", errors="ignore")
        temp = BASE / "backend" / f"upload_{secrets.token_hex(5)}{ext}"
        temp.write_bytes(content)
        try:
            if ext == ".pdf":
                return "\n".join((page.extract_text() or "") for page in PdfReader(str(temp)).pages)
            if ext == ".docx":
                return "\n".join(p.text for p in Document(str(temp)).paragraphs)
        finally:
            temp.unlink(missing_ok=True)
    except Exception:
        pass
    raise HTTPException(400, "Could not read this file. Upload a text-based PDF, DOCX, or TXT file.")

@app.get("/")
def home():
    return FileResponse(BASE / "frontend" / "index.html")

@app.get("/style.css")
def frontend_css():
    return FileResponse(BASE / "frontend" / "style.css", media_type="text/css")

@app.get("/app.js")
def frontend_javascript():
    return FileResponse(BASE / "frontend" / "app.js", media_type="application/javascript")

@app.get("/api/health")
def health():
    return {"status": "ok", "ai_configured": bool(os.getenv("GEMINI_API_KEY"))}

@app.post("/api/register")
def register(body: RegisterBody, request: Request):
    if len(body.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters.")
    salt = secrets.token_hex(16)
    try:
        with db() as con:
            cur = con.execute("INSERT INTO users(name,email,password_hash,salt) VALUES(?,?,?,?)",
                              (body.name.strip(), body.email.lower(), hash_password(body.password, salt), salt))
            uid = cur.lastrowid
            con.execute("INSERT INTO profiles(user_id,full_name) VALUES(?,?)", (uid, body.name.strip()))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "An account with this email already exists.")
    request.session["user_id"] = uid
    return {"message": "Account created", "user": {"id": uid, "name": body.name, "email": body.email}}

@app.post("/api/login")
def login(body: LoginBody, request: Request):
    with db() as con:
        row = con.execute("SELECT * FROM users WHERE email=?", (body.email.lower(),)).fetchone()
    if not row or hash_password(body.password, row["salt"]) != row["password_hash"]:
        raise HTTPException(401, "Email or password is incorrect.")
    request.session["user_id"] = row["id"]
    return {"user": {"id": row["id"], "name": row["name"], "email": row["email"]}}

@app.post("/api/logout")
def logout(request: Request):
    request.session.clear()
    return {"message": "Logged out"}

@app.get("/api/me")
def me(request: Request):
    user = current_user(request)
    return {"user": user, "profile": get_profile(user["id"])}

@app.put("/api/profile")
def update_profile(body: ProfileBody, request: Request):
    user = current_user(request)
    with db() as con:
        con.execute("""INSERT INTO profiles(user_id,full_name,education,interests,skills,experience)
        VALUES(?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET
        full_name=excluded.full_name, education=excluded.education, interests=excluded.interests,
        skills=excluded.skills, experience=excluded.experience""",
        (user["id"], body.full_name, body.education, body.interests, body.skills, body.experience))
    return {"message": "Profile saved"}

@app.get("/api/activity")
def activity(request: Request):
    user = current_user(request)
    with db() as con:
        rows = con.execute("SELECT activity_type,summary,created_at FROM activity WHERE user_id=? ORDER BY id DESC LIMIT 10", (user["id"],)).fetchall()
    return {"items": [dict(x) for x in rows]}

@app.post("/api/resume/analyze")
async def analyze_resume(request: Request, file: UploadFile = File(...)):
    user = current_user(request)
    if file.size and file.size > 5 * 1024 * 1024:
        raise HTTPException(400, "File is too large. Maximum size is 5 MB.")
    content = await file.read()
    resume = extract_text(file.filename or "resume.txt", content)
    if len(resume.strip()) < 40:
        raise HTTPException(400, "Not enough readable text was found in this resume.")
    prompt = f"""Analyze this resume for a student or job seeker.
Return clear sections: 1. Short profile summary 2. Skills identified 3. Strong points
4. Missing or unclear information 5. Improvements with examples 6. Three suitable role directions.
Do not invent experience or qualifications. Explain that this is guidance, not a hiring decision.
RESUME:\n{resume[:14000]}"""
    answer = get_granite_response(prompt)
    save_activity(user["id"], "Resume analysis", "Resume analyzed")
    return {"answer": answer, "resume_text": resume[:14000]}

@app.post("/api/job-match")
def job_match(body: MatchBody, request: Request):
    user = current_user(request)
    if not body.resume_text.strip() or not body.job_description.strip():
        raise HTTPException(400, "Please provide both resume text and job description.")
    prompt = f"""Compare the candidate resume with the job description.
Return: overall qualitative match (do not invent a precise percentage), matching skills,
missing skills, relevant experience, resume keywords, and a realistic 30-day improvement plan.
Be fair and do not claim the candidate is qualified if evidence is absent.
RESUME:\n{body.resume_text[:10000]}\n\nJOB DESCRIPTION:\n{body.job_description[:10000]}"""
    answer = get_granite_response(prompt)
    save_activity(user["id"], "Job match", "Job description compared")
    return {"answer": answer}

@app.post("/api/roadmap")
def roadmap(body: TextBody, request: Request):
    user = current_user(request)
    profile = get_profile(user["id"])
    prompt = f"""Create a realistic 8-week learning and career roadmap for this learner.
Include weekly goals, topics, small projects, practice tasks, and measurable outcomes.
Adapt it to their level; do not assume skills they did not mention.
Learner details: {json.dumps(profile)}\nGoal and extra context: {body.text}"""
    answer = get_granite_response(prompt)
    save_activity(user["id"], "Career roadmap", "Roadmap generated")
    return {"answer": answer}

@app.post("/api/interview")
def interview(body: TextBody, request: Request):
    user = current_user(request)
    prompt = f"""Act as an interview coach. Based on this role or context: {body.text}
Create 8 relevant interview questions, explain what each question tests, provide a beginner-friendly
answer structure (not fabricated personal stories), and give tips to practice. Include a mix of technical,
behavioral, and HR questions where appropriate."""
    answer = get_granite_response(prompt)
    save_activity(user["id"], "Interview practice", "Interview questions generated")
    return {"answer": answer}

@app.post("/api/chat")
def chat(body: ChatBody, request: Request):
    user = current_user(request)
    if not body.message.strip():
        raise HTTPException(400, "Type a message first.")
    profile = get_profile(user["id"])
    prompt = f"""User profile: {json.dumps(profile)}
Conversation context: {body.context or 'No additional context'}
Question: {body.message}
Answer in clear, supportive language. Ask a clarifying question if important details are missing.
Do not fabricate current job openings, live market statistics, or course prices."""
    answer = get_granite_response(prompt)
    save_activity(user["id"], "Career chat", body.message)
    return {"answer": answer}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
