
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import create_engine, Column, Integer, String, Date, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import date, timedelta

app = FastAPI()

# Database Setup
DATABASE_URL = "sqlite:///steady.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# Templates
templates = Jinja2Templates(directory="templates")

# Database Models
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, index=True)
    password = Column(String)
    logs = relationship("DailyLog", back_populates="user")

class DailyLog(Base):
    __tablename__ = "logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    day = Column(Date, default=date.today)
    effort = Column(Integer)
    substance = Column(String)
    friction = Column(String)
    user = relationship("User", back_populates="logs")

Base.metadata.create_all(bind=engine)

# Psychological Logic
def detect_decay(logs):
    if len(logs) < 5:
        return "You are building the foundation. Consistency matters more than intensity."

    efforts = [l.effort for l in logs[-5:]]
    if all(efforts[i] >= efforts[i+1] for i in range(len(efforts)-1)):
        return "Motivation may be declining. This is normal — adjust scope, not self-belief."
    return "Effort is stable. Growth is consolidating."

def get_weekly_summary(logs):
    today = date.today()
    week_ago = today - timedelta(days=7)
    week_logs = [l for l in logs if l.day >= week_ago]
    if not week_logs:
        return "No logs this week yet."
    avg_effort = sum(l.effort for l in week_logs)/len(week_logs)
    return f"Weekly Summary: Average Effort: {avg_effort:.1f} over {len(week_logs)} days. Keep going — small steps accumulate!"

def get_monthly_summary(logs):
    today = date.today()
    month_ago = today - timedelta(days=30)
    month_logs = [l for l in logs if l.day >= month_ago]
    if not month_logs:
        return "No logs this month yet."
    avg_effort = sum(l.effort for l in month_logs)/len(month_logs)
    return f"Monthly Reflection: Average Effort: {avg_effort:.1f} over {len(month_logs)} days. Look how far you’ve come!"

# Routes
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    db = SessionLocal()
    logs = db.query(DailyLog).order_by(DailyLog.day).all()
    message = detect_decay(logs)
    weekly_summary = get_weekly_summary(logs)
    monthly_summary = get_monthly_summary(logs)
    db.close()

    return templates.TemplateResponse(
        "home.html",
        {
            "request": request,
            "logs": logs,
            "message": message,
            "weekly_summary": weekly_summary,
            "monthly_summary": monthly_summary
        }
    )

@app.post("/log")
def log_day(
    effort: int = Form(...),
    substance: str = Form(...),
    friction: str = Form(...)
):
    db = SessionLocal()
    entry = DailyLog(effort=effort, substance=substance, friction=friction)
    db.add(entry)
    db.commit()
    db.close()

    return RedirectResponse(url="/", status_code=303)

