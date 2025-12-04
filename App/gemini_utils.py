import os
import google.generativeai as genai
from datetime import datetime

os.environ["GOOGLE_API_KEY"] = "AIzaSyAwtyK9TjNJmy1XY7SwBL9wTp3KFMpxg-U"
genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
model = genai.GenerativeModel("gemini-2.0-flash")

def fetch_from_gemini(university_name: str):
    prompt = f"""
    You are a university data researcher.
    Find complete structured details for the university: {university_name}

    Output format (no markdown):
    UNIVERSITY: [Full Name]
    ABOUT: [Short description, history, and location]
    UG PROGRAMS: [list]
    PG PROGRAMS: [list]
    PHD PROGRAMS: [summary]
    FEES: [UG, PG, PhD - yearly range]
    SCHOLARSHIPS: [main available scholarships]
    STUDENT GENDER RATIO: [Male %, Female %]
    FACULTY-STUDENT RATIO: [ratio]
    GLOBAL RANKING: [ranking or N/A]
    """


    response = model.generate_content(prompt)
    text = response.text.strip()
    if not text:
        return None

    data = {}
    for line in text.split("\n"):
        if ":" in line:
            key, val = line.split(":", 1)
            data[key.strip().upper()] = val.strip()
    data["LAST_UPDATED"] = datetime.now()
    return data
