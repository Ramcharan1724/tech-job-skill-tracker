import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import re

st.set_page_config(page_title="Real-Time Tech Job & Skill Tracker", page_icon="💼", layout="wide")

st.title("💼 Real-Time Tech Job & Skill Tracker")
st.markdown("Live job listings fetched from the **Himalayas Public API**, analyzed for trending tech skills. *(Data source: [Himalayas](https://himalayas.app))*")

# List of skills to scan for in job titles & descriptions
SKILLS = [
    "Python", "SQL", "Java", "JavaScript", "TypeScript", "React", "Node.js",
    "C++", "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Power BI",
    "Tableau", "Excel", "Pandas", "TensorFlow", "PyTorch", "Machine Learning",
    "FastAPI", "Django", "Flask", "Git", "PostgreSQL", "MongoDB"
]

@st.cache_data(ttl=1800)  # Cache for 30 minutes to respect API rate limits
def fetch_jobs(search_term="software"):
    url = "https://himalayas.app/jobs/api/search"
    params = {"q": search_term, "limit": 20}
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        return data.get("jobs", [])
    except Exception as e:
        st.error(f"Could not fetch live jobs: {e}")
        return []

def extract_skills(text):
    if not text:
        return []
    found = []
    for skill in SKILLS:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text, re.IGNORECASE):
            found.append(skill)
    return found

# Sidebar Controls
st.sidebar.header("🔎 Filters")
keyword = st.sidebar.text_input("Search Role / Keyword", value="intern")
st.sidebar.caption("Examples: `intern`, `python`, `data analyst`, `developer`")

if st.sidebar.button("🔄 Refresh Live Data"):
    st.cache_data.clear()

jobs_raw = fetch_jobs(keyword)

if not jobs_raw:
    st.warning("No listings returned for this keyword. Try another search term like 'python' or 'data'.")
    st.stop()

# Process Data
rows = []
skill_counts = {}

for job in jobs_raw:
    title = job.get("title", "N/A")
    company = job.get("companyName", "Unknown")
    locations = ", ".join(job.get("locationRestrictions") or ["Worldwide / Remote"])
    emp_type = job.get("employmentType", "N/A")
    desc = job.get("description", "")
    link = job.get("applicationLink") or "https://himalayas.app/jobs"

    matched_skills = extract_skills(f"{title} {desc}")
    for s in matched_skills:
        skill_counts[s] = skill_counts.get(s, 0) + 1

    rows.append({
        "Role": title,
        "Company": company,
        "Location / Eligibility": locations,
        "Type": emp_type,
        "Detected Skills": ", ".join(matched_skills) if matched_skills else "Not specified",
        "Apply Link": link,
    })

df = pd.DataFrame(rows)

# KPI Row
col1, col2, col3 = st.columns(3)
col1.metric("Live Listings Analyzed", len(df))
col2.metric("Unique Skills Detected", len(skill_counts))
top_skill = max(skill_counts, key=skill_counts.get) if skill_counts else "N/A"
col3.metric("Top Trending Skill", top_skill)

# Trending Skills Chart
st.subheader("📊 Most Demanded Skills")
if skill_counts:
    skills_df = pd.DataFrame(list(skill_counts.items()), columns=["Skill", "Mentions"]).sort_values("Mentions", ascending=True)
    fig = px.bar(
        skills_df.tail(15),
        x="Mentions",
        y="Skill",
        orientation="h",
        color="Mentions",
        color_continuous_scale="Tealgrn",
        title=f"Top Skills Mentioned for '{keyword}' Roles"
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No matching skills found in the current batch of listings.")

# Job Listings Table
st.subheader("📋 Live Listings")
st.dataframe(
    df,
    column_config={"Apply Link": st.column_config.LinkColumn("Apply")},
    use_container_width=True,
    hide_index=True
)
