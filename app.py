"""AI Product Manager - Streamlit app.

Turns a one-line project idea into requirements, a weekly timeline, risks and
per-team goals using a LangGraph workflow, then tracks team progress and
exports PDF reports (optionally emailed).
"""
import os
import sqlite3
import smtplib
import tempfile
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from fpdf import FPDF

from graph import create_graph
from state import AgentState

# set_page_config must be the first Streamlit call
st.set_page_config(page_title="AI Product Manager", page_icon="🚀", layout="wide",
                   initial_sidebar_state="expanded")
load_dotenv()

TEAMS = ["Tech", "Sales", "Marketing"]
TEAM_ICON = {"Tech": "🛠️", "Sales": "💼", "Marketing": "📣"}
TEAM_COLOR = {"Tech": "#818cf8", "Sales": "#34d399", "Marketing": "#fbbf24"}
EXAMPLES = ["Ride booking app like Uber", "Online learning platform for courses",
            "Ecommerce shopping website", "Hospital management system"]

# ---------------------------------------------------------------- styling
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
#MainMenu, footer, header [data-testid="stToolbar"] { visibility: hidden; }
.block-container { padding-top: 2rem; max-width: 1250px; }
.hero { padding: 2.2rem 2rem; border-radius: 22px; margin-bottom: 1.4rem;
  background: radial-gradient(1200px 300px at 0% 0%, rgba(99,102,241,.35), transparent 60%),
              radial-gradient(900px 300px at 100% 100%, rgba(34,211,238,.22), transparent 60%), #111936;
  border: 1px solid rgba(148,163,184,.18); }
.hero h1 { font-size: 2.3rem; font-weight: 800; margin: 0 0 .3rem 0; letter-spacing: -.5px; }
.hero h1 span { background: linear-gradient(90deg,#818cf8,#22d3ee); -webkit-background-clip: text;
  background-clip: text; color: transparent; }
.hero p { color: #9aa6c4; margin: 0; max-width: 680px; }
.card { background: #131a33; border: 1px solid rgba(148,163,184,.16); border-radius: 18px;
  padding: 1.2rem 1.3rem; height: 100%; }
.card h4 { margin: 0 0 .6rem 0; font-size: 1rem; }
.chip { display: inline-block; padding: 4px 12px; margin: 3px 4px 3px 0; border-radius: 999px;
  background: rgba(129,140,248,.14); border: 1px solid rgba(129,140,248,.3); font-size: .82rem; }
.risk { padding: 9px 12px; margin: 6px 0; border-radius: 10px; background: rgba(251,113,133,.08);
  border-left: 3px solid #fb7185; font-size: .9rem; }
.kpi { background: #131a33; border: 1px solid rgba(148,163,184,.16); border-radius: 16px; padding: 1rem 1.2rem; }
.kpi b { font-size: 1.9rem; font-weight: 800; display: block; }
.kpi span { color: #9aa6c4; font-size: .82rem; }
.teamhead { font-weight: 700; font-size: 1.05rem; margin-bottom: .6rem; }
.stButton > button { border-radius: 12px; font-weight: 600; }
.stButton > button[kind="primary"] { background: linear-gradient(135deg,#6366f1,#22d3ee); border: none; }
div[data-testid="stProgress"] > div > div > div { background: linear-gradient(90deg,#6366f1,#22d3ee); }
section[data-testid="stSidebar"] { border-right: 1px solid rgba(148,163,184,.14); }
.login-wrap { max-width: 430px; margin: 6vh auto 0 auto; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- auth
def _setting(key, default):
    try:
        return st.secrets[key]
    except Exception:
        return os.getenv(key, default)


APP_USER = _setting("APP_USER", "admin")
APP_PASS = _setting("APP_PASS", "1234")
USING_DEMO_LOGIN = (APP_USER, APP_PASS) == ("admin", "1234")

st.session_state.setdefault("logged_in", False)

if not st.session_state.logged_in:
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.markdown('<div class="login-wrap"><div class="hero" style="text-align:center">'
                    '<h1>🚀 <span>AI Product Manager</span></h1>'
                    '<p style="margin:auto">Sign in to plan, track and report on your product.</p></div></div>',
                    unsafe_allow_html=True)
        with st.form("login"):
            user = st.text_input("Username")
            pwd = st.text_input("Password", type="password")
            if st.form_submit_button("Sign in", type="primary", use_container_width=True):
                if user == APP_USER and pwd == APP_PASS:
                    st.session_state.logged_in = True
                    st.rerun()
                else:
                    st.error("Invalid credentials")
        if USING_DEMO_LOGIN:
            st.caption("Demo login: **admin** / **1234**")
    st.stop()


# ---------------------------------------------------------------- database
@st.cache_resource
def get_conn():
    conn = sqlite3.connect(os.getenv("DB_PATH", "progress.db"), check_same_thread=False)
    conn.execute("""CREATE TABLE IF NOT EXISTS progress (
        team TEXT, goal TEXT, value INTEGER, PRIMARY KEY (team, goal))""")
    conn.commit()
    return conn


conn = get_conn()


def get_progress(team, goal):
    row = conn.execute("SELECT value FROM progress WHERE team=? AND goal=?", (team, goal)).fetchone()
    return row[0] if row else 0


def update_progress(team, goal):
    val = min(get_progress(team, goal) + 10, 100)
    conn.execute("""INSERT INTO progress(team, goal, value) VALUES (?, ?, ?)
                    ON CONFLICT(team, goal) DO UPDATE SET value=?""", (team, goal, val, val))
    conn.commit()


# ---------------------------------------------------------------- domain helpers
def assign_teams(tasks):
    teams = {t: [] for t in TEAMS}
    for task in tasks:
        t = task["title"].lower()
        if "api" in t or "backend" in t:
            teams["Tech"].append(task)
        elif "user" in t or "customer" in t:
            teams["Sales"].append(task)
        else:
            teams["Marketing"].append(task)
    return teams


def generate_team_goals(team, project_desc):
    desc = project_desc.lower()
    if team == "Tech":
        if "ride" in desc:
            return ["Develop ride booking system", "Implement GPS tracking", "Driver onboarding system",
                    "Payment integration", "Optimize backend performance"]
        if "learning" in desc:
            return ["Course management system", "Video streaming module", "Quiz system",
                    "Authentication system", "Platform optimization"]
        return ["System architecture design", "Backend development", "Database setup",
                "API integration", "Testing and deployment"]
    if team == "Sales":
        return ["Pricing strategy", "Customer targeting", "Sales funnel", "Onboarding process", "Partnership strategy"]
    return ["Brand positioning", "Social media campaigns", "SEO optimization", "Ad campaigns", "Performance tracking"]


def safe_text(text):
    return str(text).encode("latin-1", "replace").decode("latin-1")


def generate_pdf(team, goals, project_desc):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt=safe_text(f"{team} Team Report"), ln=True)
    pdf.cell(200, 10, txt="Project:", ln=True)
    pdf.multi_cell(0, 8, safe_text(project_desc))
    pdf.cell(200, 10, txt="Goals:", ln=True)
    for g in goals:
        pdf.cell(200, 8, txt=safe_text(f"- {g}"), ln=True)
    pdf.cell(200, 10, txt="Weekly Tasks:", ln=True)
    for i, g in enumerate(goals):
        pdf.cell(200, 8, txt=safe_text(f"Week {i + 1}: {g}"), ln=True)
    pdf.cell(200, 10, txt="Progress:", ln=True)
    for g in goals:
        pdf.cell(200, 8, txt=safe_text(f"{g} - {get_progress(team, g)}%"), ln=True)
    path = os.path.join(tempfile.gettempdir(), f"{team}_report.pdf")
    pdf.output(path)
    with open(path, "rb") as fh:
        return fh.read()


def send_email(to_email, subject, pdf_bytes, filename):
    sender, password = os.getenv("EMAIL_USER") or _setting("EMAIL_USER", ""), os.getenv("EMAIL_PASS") or _setting("EMAIL_PASS", "")
    if not sender or not password:
        raise RuntimeError("EMAIL_USER / EMAIL_PASS are not configured.")
    msg = MIMEMultipart()
    msg["From"], msg["To"], msg["Subject"] = sender, to_email, subject
    msg.attach(MIMEText("Attached is your team report.", "plain"))
    part = MIMEBase("application", "octet-stream")
    part.set_payload(pdf_bytes)
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f"attachment; filename={filename}")
    msg.attach(part)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.send_message(msg)


def run_workflow(description):
    state = AgentState(project_description=description, requirements=[], tasks=[], prioritized_tasks=[],
                       timeline_estimates={}, risks=[], documentation="")
    return create_graph().invoke(state)


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### 🚀 AI Product Manager")
    page = st.radio("Navigate", ["Plan Studio", "Team Board", "Analytics"], label_visibility="collapsed")
    st.divider()
    if st.session_state.get("project"):
        st.caption("Active project")
        st.write(st.session_state["project"][:90])
    if st.button("Sign out", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

st.markdown('<div class="hero"><h1>Turn an idea into a <span>delivery plan</span></h1>'
            '<p>A six-step LangGraph workflow produces requirements, tasks, a weekly timeline and risks. '
            'Then track every team\'s progress and share PDF reports.</p></div>', unsafe_allow_html=True)

has_plan = "result" in st.session_state

# ================================================================ PLAN STUDIO
if page == "Plan Studio":
    st.markdown("#### 💡 Describe your product")
    cols = st.columns(len(EXAMPLES))
    for col, ex in zip(cols, EXAMPLES):
        if col.button(ex, key=f"ex_{ex}", use_container_width=True):
            st.session_state["idea"] = ex
    idea = st.text_area("Project idea", key="idea", height=90,
                        placeholder="e.g. A ride booking app with live tracking and driver onboarding")

    with st.expander("📧 Email team reports (optional)"):
        c1, c2, c3 = st.columns(3)
        emails = {"Tech": c1.text_input("Tech email"), "Sales": c2.text_input("Sales email"),
                  "Marketing": c3.text_input("Marketing email")}
        st.caption("Needs EMAIL_USER and EMAIL_PASS (Gmail app password) set as environment variables or Streamlit secrets.")

    if st.button("✨ Generate plan", type="primary"):
        if not idea.strip():
            st.warning("Please describe your project first.")
        else:
            with st.spinner("Running the agent workflow..."):
                result = run_workflow(idea.strip())
            st.session_state["result"] = result
            st.session_state["project"] = idea.strip()
            st.session_state["teams"] = assign_teams(result["tasks"])
            has_plan = True
            sent, failed = [], []
            for team, mail in emails.items():
                if mail.strip():
                    try:
                        send_email(mail.strip(), f"{team} Report",
                                   generate_pdf(team, generate_team_goals(team, idea), idea), f"{team}_report.pdf")
                        sent.append(team)
                    except Exception as exc:
                        failed.append(f"{team}: {exc}")
            if sent:
                st.success("Emailed: " + ", ".join(sent))
            for msg in failed:
                st.error("Email failed - " + msg)

    if has_plan:
        res, project = st.session_state["result"], st.session_state["project"]
        st.success("Plan generated")
        k1, k2, k3, k4 = st.columns(4)
        for col, (num, lab) in zip([k1, k2, k3, k4], [(len(res["requirements"]), "Requirements"),
                                                      (len(res["tasks"]), "Tasks"),
                                                      (len(res["timeline_estimates"]), "Weeks planned"),
                                                      (len(res["risks"]), "Risks flagged")]):
            col.markdown(f'<div class="kpi"><b>{num}</b><span>{lab}</span></div>', unsafe_allow_html=True)
        st.write("")

        left, right = st.columns([1.25, 1])
        with left:
            st.markdown("##### 🗓️ Timeline")
            tl = res["timeline_estimates"]
            titles = list(tl.keys())
            weeks = [int(str(v).split()[-1]) for v in tl.values()]
            fig = go.Figure(go.Bar(y=titles, x=[1] * len(titles), base=[w - 1 for w in weeks], orientation="h",
                                   marker=dict(color=weeks, colorscale=[[0, "#6366f1"], [1, "#22d3ee"]]),
                                   hovertemplate="%{y}<br>Week %{customdata}<extra></extra>", customdata=weeks))
            fig.update_layout(height=60 + 48 * len(titles), margin=dict(l=0, r=10, t=10, b=0), template="plotly_dark",
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              xaxis=dict(title="Week", dtick=1, range=[0, max(weeks) + 0.2]),
                              yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig, use_container_width=True)
        with right:
            st.markdown('<div class="card"><h4>✅ Requirements</h4>' +
                        "".join(f'<span class="chip">{r}</span>' for r in res["requirements"]) + "</div>",
                        unsafe_allow_html=True)
            st.write("")
            st.markdown('<div class="card"><h4>⚠️ Risks</h4>' +
                        "".join(f'<div class="risk">{r}</div>' for r in res["risks"]) + "</div>",
                        unsafe_allow_html=True)

        st.markdown("##### 📄 Team reports")
        pcols = st.columns(3)
        for col, team in zip(pcols, TEAMS):
            goals = generate_team_goals(team, project)
            col.download_button(f"{TEAM_ICON[team]} {team} report (PDF)", data=generate_pdf(team, goals, project),
                                file_name=f"{team}_report.pdf", mime="application/pdf",
                                use_container_width=True, key=f"dl_{team}")
        with st.expander("Raw project document"):
            st.code(res["documentation"].strip(), language="markdown")
    else:
        st.info("Describe a product above and press **Generate plan** to see your timeline, requirements and risks.")

# ================================================================ TEAM BOARD
elif page == "Team Board":
    if not has_plan:
        st.info("Generate a plan in **Plan Studio** first.")
    else:
        project = st.session_state["project"]
        st.markdown(f"#### 📋 Team goals for: *{project}*")
        cols = st.columns(3)
        for col, team in zip(cols, TEAMS):
            with col:
                goals = generate_team_goals(team, project)
                avg = sum(get_progress(team, g) for g in goals) / len(goals)
                st.markdown(f'<div class="card"><div class="teamhead" style="color:{TEAM_COLOR[team]}">'
                            f'{TEAM_ICON[team]} {team} <span style="float:right;color:#9aa6c4;font-weight:500">'
                            f'{avg:.0f}%</span></div></div>', unsafe_allow_html=True)
                for g in goals:
                    val = get_progress(team, g)
                    a, b = st.columns([3.2, 1])
                    a.markdown(f"**{g}**  \n<span style='color:#9aa6c4;font-size:.8rem'>{val}% complete</span>",
                               unsafe_allow_html=True)
                    b.button("+10%", key=f"{team}_{g}", on_click=update_progress, args=(team, g),
                             disabled=val >= 100, use_container_width=True)
                    st.progress(val / 100)

# ================================================================ ANALYTICS
else:
    rows = conn.execute("SELECT team, goal, value FROM progress").fetchall()
    if not rows:
        st.info("No progress recorded yet. Update goals on the **Team Board** and they will appear here.")
    else:
        df = pd.DataFrame(rows, columns=["Team", "Goal", "Progress"])
        summary = df.groupby("Team", as_index=False)["Progress"].mean()
        overall = df["Progress"].mean()
        k1, k2, k3 = st.columns(3)
        for col, (num, lab) in zip([k1, k2, k3], [(f"{overall:.0f}%", "Overall progress"),
                                                  (str(len(df)), "Goals tracked"),
                                                  (str(int((df['Progress'] >= 100).sum())), "Goals completed")]):
            col.markdown(f'<div class="kpi"><b>{num}</b><span>{lab}</span></div>', unsafe_allow_html=True)
        st.write("")
        c1, c2 = st.columns([1.3, 1])
        with c1:
            fig = px.bar(df, x="Progress", y="Goal", color="Team", orientation="h", range_x=[0, 100],
                         color_discrete_map=TEAM_COLOR, template="plotly_dark")
            fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig2 = px.pie(summary, names="Team", values="Progress", hole=0.55, color="Team",
                          color_discrete_map=TEAM_COLOR, template="plotly_dark", title="Share of progress")
            fig2.update_layout(height=420, margin=dict(l=0, r=0, t=40, b=0), paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, use_container_width=True)
        st.dataframe(df, use_container_width=True, hide_index=True)
