from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime, timedelta
import csv
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import os
import google.generativeai as genai
import pandas as pd
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect

# =========================
# Gemini AI setup
# =========================
os.environ["GOOGLE_API_KEY"] = os.environ.get("GOOGLE_API_KEY", "AIzaSyBRFK5r2bQqlHos4Dz6nvMNTjsEuxiX5A0")
genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
model = genai.GenerativeModel("gemini-2.0-flash")

# =========================
# MongoDB setup
# =========================
MONGO_URI = "mongodb://localhost:27017"
client = MongoClient(MONGO_URI)
db = client["University_Data"]
collection = db["University"]
pending_collection = db["pending_requests"]
# NEW: Student Collection
student_collection = db["students"]
# =========================
# Field normalization helpers
# =========================
FIELD_MAP = {
    "FACULTY STAFF": "FACULTY_STAFF",
    "STUDENT GENDER RATIO": "STUDENT_GENDER_RATIO",
    "PG PROGRAMS": "PG_PROGRAMS",
    "PHD PROGRAMS": "PHD_PROGRAMS",
    "UG PROGRAMS": "UG_PROGRAMS",
    "GLOBAL RANKING": "GLOBAL_RANKING",
    "INTERNATIONAL STUDENTS": "INTERNATIONAL_STUDENTS"
}

def normalize_doc(doc):
    new = {}
    for k, v in doc.items():
        if k in FIELD_MAP:
            new_key = FIELD_MAP[k]
        else:
            new_key = k.replace(" ", "_")
        new[new_key] = v
    return new

# =========================
# Gemini fetch
# =========================
def is_outdated(last_updated):
    if not last_updated:
        return True
    return datetime.now() - last_updated > timedelta(days=7)

def fetch_from_gemini(university_name):
    prompt = f"""
You are a university data researcher. Provide comprehensive structured details for university: {university_name}

Return ONLY valid JSON format (no markdown, no code blocks, no extra text):
{{
  "college_name": "{university_name}",
  "country": "Country name",
  "about": "Detailed description including history, establishment year, and location of the college",
  "location": "City, State/Country",
  "summary": "Brief 2-3 sentence summary about the college's reputation and strengths",
  "ug_programs": ["B.Tech Computer Science", "B.Tech Mechanical Engineering", "B.A Economics"],
  "pg_programs": ["M.Tech Computer Science", "MBA", "M.Sc Physics"],
  "phd_programs": ["PhD Computer Science", "PhD Physics", "PhD Economics"],
  "fees": {{
    "ug_yearly_min": 50000,
    "ug_yearly_max": 150000,
    "pg_yearly_min": 100000,
    "pg_yearly_max": 300000,
    "phd_yearly_min": 0,
    "phd_yearly_max": 50000
  }},
  "scholarships": ["Merit-based scholarship", "Need-based scholarship", "Government scholarship"],
  "student_gender_ratio": {{
    "male_percentage": 60,
    "female_percentage": 40
  }},
  "faculty_staff": 500,
  "international_students": 100,
  "global_ranking": "Top 100 or specific rank",
  "departments": ["Computer Science", "Mechanical Engineering", "Civil Engineering"],
  "student_statistics": [
    {{"category": "Total students (2025)", "value": 10000}},
    {{"category": "Undergraduate (UG) students (2025)", "value": 7000}},
    {{"category": "Postgraduate (PG) students (2025)", "value": 2500}},
    {{"category": "Male students (2025)", "value": 6000}},
    {{"category": "Female students (2025)", "value": 4000}},
    {{"category": "International students (2025)", "value": 100}},
    {{"category": "Total students placed (2025)", "value": 1500}},
    {{"category": "UG 4-year students placed (2025)", "value": 1000}},
    {{"category": "UG 5-year students placed (2025)", "value": 200}},
    {{"category": "PG 2-year students placed (2025)", "value": 300}},
    {{"category": "Placement rate (UG 4-year, 2025)", "value": 80}}
  ],
  "additional_details": [
    {{"category": "NIRF Ranking (Engineering)", "value": "50"}},
    {{"category": "Times Higher Education World University Rankings", "value": 500}},
    {{"category": "Student–faculty ratio", "value": 15}},
    {{"category": "Median CTC (2025)", "value": "INR 10 LPA"}},
    {{"category": "Median CTC (UG 4-year, 2025)", "value": "₹8 LPA"}},
    {{"category": "Median CTC (UG 5-year, 2025)", "value": "₹9 LPA"}},
    {{"category": "Median CTC (PG 2-year, 2025)", "value": "₹12 LPA"}}
  ],
  "sources": ["https://university-website.edu", "https://official-source.com"]
}}

Provide realistic data based on the university's actual information. Use approximate values if exact data is unavailable.
"""
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        
        # Remove markdown code blocks if present
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()
        
        # Parse JSON response
        data = json.loads(text)
        
        # Add metadata
        data["LAST_UPDATED"] = datetime.now()
        
        # Convert to uppercase keys for compatibility with existing system
        normalized_data = {
            "UNIVERSITY": data.get("college_name", university_name),
            "COUNTRY": data.get("country", ""),
            "ABOUT": data.get("about", ""),
            "LOCATION": data.get("location", ""),
            "SUMMARY": data.get("summary", ""),
            "UG_PROGRAMS": ", ".join(data.get("ug_programs", [])) if isinstance(data.get("ug_programs"), list) else data.get("ug_programs", ""),
            "PG_PROGRAMS": ", ".join(data.get("pg_programs", [])) if isinstance(data.get("pg_programs"), list) else data.get("pg_programs", ""),
            "PHD_PROGRAMS": ", ".join(data.get("phd_programs", [])) if isinstance(data.get("phd_programs"), list) else data.get("phd_programs", ""),
            "FEES": json.dumps(data.get("fees", {})),
            "SCHOLARSHIPS": ", ".join(data.get("scholarships", [])) if isinstance(data.get("scholarships"), list) else data.get("scholarships", ""),
            "STUDENT_GENDER_RATIO": json.dumps(data.get("student_gender_ratio", {})),
            "FACULTY_STAFF": str(data.get("faculty_staff", "")),
            "INTERNATIONAL_STUDENTS": str(data.get("international_students", "")),
            "GLOBAL_RANKING": str(data.get("global_ranking", "")),
            "DEPARTMENTS": ", ".join(data.get("departments", [])) if isinstance(data.get("departments"), list) else data.get("departments", ""),
            "STUDENT_STATISTICS": json.dumps(data.get("student_statistics", [])),
            "ADDITIONAL_DETAILS": json.dumps(data.get("additional_details", [])),
            "SOURCES": ", ".join(data.get("sources", [])) if isinstance(data.get("sources"), list) else data.get("sources", ""),
            "LAST_UPDATED": datetime.now()
        }
        
        return normalized_data

    except Exception as e:
        print("Error fetching from Gemini:", e)
        print("Response text:", text if 'text' in locals() else "No response")
        return None


# =========================
# Views
# =========================

def home(request):
    docs = list(collection.find().sort("LAST_UPDATED", -1).limit(10))
    history = []
    for d in docs:
        name = d.get("UNIVERSITY") or d.get("UNIVERSITY".replace(" ", "_"))
        if name:
            history.append(name)
    return render(request, "university/home.html", {"history": history})


def search_university(request):
    uni_name = request.GET.get("university_name") or request.GET.get("q") or ""
    uni_name = uni_name.strip()
    if not uni_name:
        return JsonResponse({"error": "No university name provided"}, status=400)

    record = collection.find_one({"UNIVERSITY": {"$regex": f"^{uni_name}$", "$options": "i"}})
    if record:
        record = normalize_doc(record)
        record["id"] = str(record.get("_id", record.get("id", "")))
        if "_id" in record:
            del record["_id"]

        for k, v in list(record.items()):
            if isinstance(v, datetime):
                record[k] = v.strftime("%Y-%m-%d %H:%M:%S")

        return JsonResponse(record)

    # --------------------------
    # FIX: prevent duplicate pending requests
    # --------------------------
    existing_pending = pending_collection.find_one({
        "$or": [
            {"university_name": {"$regex": uni_name, "$options": "i"}},
            {"searched_data.UNIVERSITY": {"$regex": uni_name, "$options": "i"}}
        ]
    })
    # --------------------------

    internet_data = fetch_from_gemini(uni_name)
    if not internet_data:
        return JsonResponse({"error": "Not found online"}, status=404)

    if not existing_pending:
        pending_doc = {
            "university_name": uni_name,
            "searched_data": internet_data,
            "status": "pending",
            "requested_at": datetime.now()
        }
        pending_collection.insert_one(pending_doc)

    out = internet_data.copy()
    out["requested"] = True
    out["requested_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return JsonResponse(out)


def all_colleges(request):
    docs = list(collection.find({}, {"_id": 0}))
    universities = []

    for d in docs:
        u = normalize_doc(d)
        for k, v in list(u.items()):
            if isinstance(v, datetime):
                u[k] = v.strftime("%Y-%m-%d %H:%M:%S")

        universities.append(u)

    return render(request, "university/all_colleges.html", {"universities": universities})


def export_universities_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="universities.csv"'
    writer = csv.writer(response)

    writer.writerow(["UNIVERSITY", "ABOUT", "FACULTY_STAFF", "FEES", "GLOBAL_RANKING"])

    for u in collection.find():
        u = normalize_doc(u)
        writer.writerow([
            u.get("UNIVERSITY", ""),
            u.get("ABOUT", ""),
            u.get("FACULTY_STAFF", ""),
            u.get("FEES", ""),
            u.get("GLOBAL_RANKING", "")
        ])
    return response


def export_universities_pdf(request):
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="universities.pdf"'
    p = canvas.Canvas(response, pagesize=letter)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(200, 770, "List of Universities")
    p.setFont("Helvetica", 12)
    y = 740

    for u in collection.find():
        u = normalize_doc(u)
        p.drawString(100, y, f"- {u.get('UNIVERSITY', '')}")
        y -= 20
        if y < 50:
            p.showPage()
            p.setFont("Helvetica", 12)
            y = 750

    p.save()
    return response


# =========================
# Authentication
# =========================

def user_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect("admin_dashboard")
        else:
            messages.error(request, "Invalid username or password")
    return render(request, "university/login.html")


@login_required
def user_logout(request):
    logout(request)
    return redirect("home")


# =========================
# Admin Dashboard
# =========================

@login_required
def admin_dashboard(request):
    docs = list(collection.find())

    universities = []
    for d in docs:
        u = normalize_doc(d)
        u["id"] = str(d["_id"])
        for k, v in list(u.items()):
            if isinstance(v, datetime):
                u[k] = v.strftime("%Y-%m-%d %H:%M:%S")
        universities.append(u)

    return render(request, "university/admin_dashboard.html", {
        "universities": universities
    })


@csrf_exempt
@login_required
def add_university(request):
    if request.method == "POST":
        data = {
            "UNIVERSITY": request.POST.get("UNIVERSITY"),
            "ABOUT": request.POST.get("ABOUT"),
            "FACULTY_STAFF": request.POST.get("FACULTY_STAFF"),
            "FEES": request.POST.get("FEES"),
            "GLOBAL_RANKING": request.POST.get("GLOBAL_RANKING"),
            "INTERNATIONAL_STUDENTS": request.POST.get("INTERNATIONAL_STUDENTS"),
            "LAST_UPDATED": datetime.now(),
            "PG_PROGRAMS": request.POST.get("PG_PROGRAMS"),
            "PHD_PROGRAMS": request.POST.get("PHD_PROGRAMS"),
            "SCHOLARSHIPS": request.POST.get("SCHOLARSHIPS"),
            "STUDENT_GENDER_RATIO": request.POST.get("STUDENT_GENDER_RATIO"),
            "UG_PROGRAMS": request.POST.get("UG_PROGRAMS"),
        }
        
        # Print all university data before storing
        print(f"\n{'='*60}")
        print(f"🏛️  ADDING NEW UNIVERSITY: {data.get('UNIVERSITY')}")
        print(f"{'='*60}")
        print(f"📖 ABOUT: {data.get('ABOUT')}")
        print(f"👥 FACULTY_STAFF: {data.get('FACULTY_STAFF')}")
        print(f"💰 FEES: {data.get('FEES')}")
        print(f"🏆 GLOBAL_RANKING: {data.get('GLOBAL_RANKING')}")
        print(f"🌍 INTERNATIONAL_STUDENTS: {data.get('INTERNATIONAL_STUDENTS')}")
        print(f"🎓 UG_PROGRAMS: {data.get('UG_PROGRAMS')}")
        print(f"📚 PG_PROGRAMS: {data.get('PG_PROGRAMS')}")
        print(f"🔬 PHD_PROGRAMS: {data.get('PHD_PROGRAMS')}")
        print(f"💵 SCHOLARSHIPS: {data.get('SCHOLARSHIPS')}")
        print(f"⚖️  STUDENT_GENDER_RATIO: {data.get('STUDENT_GENDER_RATIO')}")
        print(f"🕒 LAST_UPDATED: {data.get('LAST_UPDATED')}")
        print(f"{'='*60}\n")
        
        collection.insert_one(data)
        messages.success(request, "University added successfully!")
        return redirect("admin_dashboard")
    return render(request, "university/add_university.html")


@login_required
def edit_university(request, uni_id):
    doc = collection.find_one({"_id": ObjectId(uni_id)})
    if not doc:
        messages.error(request, "University not found")
        return redirect("admin_dashboard")

    u = normalize_doc(doc)
    u["id"] = str(doc.get("_id"))

    if request.method == "POST":
        updated = {
            "UNIVERSITY": request.POST.get("UNIVERSITY"),
            "ABOUT": request.POST.get("ABOUT"),
            "FACULTY_STAFF": request.POST.get("FACULTY_STAFF"),
            "FEES": request.POST.get("FEES"),
            "GLOBAL_RANKING": request.POST.get("GLOBAL_RANKING"),
            "INTERNATIONAL_STUDENTS": request.POST.get("INTERNATIONAL_STUDENTS"),
            "LAST_UPDATED": datetime.now(),
            "PG_PROGRAMS": request.POST.get("PG_PROGRAMS"),
            "PHD_PROGRAMS": request.POST.get("PHD_PROGRAMS"),
            "SCHOLARSHIPS": request.POST.get("SCHOLARSHIPS"),
            "STUDENT_GENDER_RATIO": request.POST.get("STUDENT_GENDER_RATIO"),
            "UG_PROGRAMS": request.POST.get("UG_PROGRAMS"),
        }
        collection.update_one({"_id": ObjectId(uni_id)}, {"$set": updated})
        messages.success(request, "University updated successfully!")
        return redirect("admin_dashboard")

    return render(request, "university/edit_university.html", {"uni": u})


@login_required
def delete_university(request, uni_id):
    collection.delete_one({"_id": ObjectId(uni_id)})
    messages.success(request, "University deleted successfully!")
    return redirect("admin_dashboard")


# =========================
# Pending Requests
# =========================

@login_required
def pending_requests(request):
    reqs = []

    for r in pending_collection.find().sort("requested_at", -1):
        rr = r.copy()
        rr["id"] = str(rr.get("_id"))

        if "searched_data" in rr:
            rr["searched_data"] = normalize_doc(rr["searched_data"])
            sd = rr["searched_data"]
            for k, v in list(sd.items()):
                if isinstance(v, datetime):
                    sd[k] = v.strftime("%Y-%m-%d %H:%M:%S")

        reqs.append(rr)

    return render(request, "university/pending_requests.html", {"requests": reqs})


@login_required
def approve_request(request, req_id):
    req = pending_collection.find_one({"_id": ObjectId(req_id)})
    if not req:
        messages.error(request, "Request not found")
        return redirect("pending_requests")

    data = req.get("searched_data") or {}
    data["LAST_UPDATED"] = datetime.now()

    collection.insert_one(data)
    pending_collection.delete_one({"_id": ObjectId(req_id)})

    messages.success(request, f"Approved and added '{req.get('university_name')}' to database.")
    return redirect("pending_requests")


@login_required
def reject_request(request, req_id):
    pending_collection.delete_one({"_id": ObjectId(req_id)})
    messages.success(request, "Request rejected and removed.")
    return redirect("pending_requests")


@login_required
def edit_request(request, req_id):
    req = pending_collection.find_one({"_id": ObjectId(req_id)})
    if not req:
        messages.error(request, "Request not found")
        return redirect("pending_requests")

    sd = normalize_doc(req.get("searched_data", {}))
    sd["id"] = str(req.get("_id"))

    if request.method == "POST":
        updated_searched = {
            "UNIVERSITY": request.POST.get("UNIVERSITY"),
            "ABOUT": request.POST.get("ABOUT"),
            "FACULTY_STAFF": request.POST.get("FACULTY_STAFF"),
            "FEES": request.POST.get("FEES"),
            "GLOBAL_RANKING": request.POST.get("GLOBAL_RANKING"),
            "INTERNATIONAL_STUDENTS": request.POST.get("INTERNATIONAL_STUDENTS"),
            "PG_PROGRAMS": request.POST.get("PG_PROGRAMS"),
            "PHD_PROGRAMS": request.POST.get("PHD_PROGRAMS"),
            "SCHOLARSHIPS": request.POST.get("SCHOLARSHIPS"),
            "STUDENT_GENDER_RATIO": request.POST.get("STUDENT_GENDER_RATIO"),
            "UG_PROGRAMS": request.POST.get("UG_PROGRAMS"),
            "LAST_UPDATED": datetime.now()
        }

        pending_collection.update_one(
            {"_id": ObjectId(req_id)},
            {"$set": {"searched_data": updated_searched, "status": "pending"}}
        )

        messages.success(request, "Request updated.")
        return redirect("pending_requests")

    return render(request, "university/edit_request.html", {"req": sd})


@login_required
def admin_upload_colleges(request):
    if request.method == "POST":
        file = request.FILES.get("file")
        if not file:
            messages.error(request, "No file selected")
            return redirect("admin-upload")

        ext = file.name.split(".")[-1].lower()

        try:
            import pandas as pd

            # Read Excel
            if ext in ["xlsx", "xls"]:
                df = pd.read_excel(file)

            # Read CSV
            elif ext == "csv":
                df = pd.read_csv(file)

            else:
                messages.error(request, "Unsupported file format. Upload CSV or Excel.")
                return redirect("admin-upload")

            # Loop through each row in the file
            for _, row in df.iterrows():
                uni_name = str(row.get("UNIVERSITY", "")).strip()

                if not uni_name:
                    continue  # Skip if no university name

                # Replace empty values with "NA"
                data = {
                    "UNIVERSITY": uni_name,
                    "ABOUT": row.get("ABOUT") if pd.notna(row.get("ABOUT")) else "NA",
                    "FACULTY_STAFF": row.get("FACULTY_STAFF") if pd.notna(row.get("FACULTY_STAFF")) else "NA",
                    "FEES": row.get("FEES") if pd.notna(row.get("FEES")) else "NA",
                    "GLOBAL_RANKING": row.get("GLOBAL_RANKING") if pd.notna(row.get("GLOBAL_RANKING")) else "NA",
                    "INTERNATIONAL_STUDENTS": row.get("INTERNATIONAL_STUDENTS") if pd.notna(row.get("INTERNATIONAL_STUDENTS")) else "NA",
                    "UG_PROGRAMS": row.get("UG_PROGRAMS") if pd.notna(row.get("UG_PROGRAMS")) else "NA",
                    "PG_PROGRAMS": row.get("PG_PROGRAMS") if pd.notna(row.get("PG_PROGRAMS")) else "NA",
                    "PHD_PROGRAMS": row.get("PHD_PROGRAMS") if pd.notna(row.get("PHD_PROGRAMS")) else "NA",
                    "SCHOLARSHIPS": row.get("SCHOLARSHIPS") if pd.notna(row.get("SCHOLARSHIPS")) else "NA",
                    "STUDENT_GENDER_RATIO": row.get("STUDENT_GENDER_RATIO") if pd.notna(row.get("STUDENT_GENDER_RATIO")) else "NA",
                    "LAST_UPDATED": datetime.now()
                }

                # DELETE existing university data
                collection.delete_one({"UNIVERSITY": uni_name})

                # INSERT fresh data
                collection.insert_one(data)

            messages.success(request, "Upload successful! Old data replaced with new file input.")
            return redirect("admin_dashboard")

        except Exception as e:
            print("ERROR:", e)
            messages.error(request, "Failed to upload file.")
            return redirect("admin-upload")

    return render(request, "university/admin_upload.html")

import json
import re
import requests
from django.http import JsonResponse
from django.utils.html import escape
from django.views.decorators.csrf import csrf_exempt

# Example: collection is your MongoDB or any database
# from .mongo_utils import collection, normalize_doc

@csrf_exempt
def chatbot_ask(request):
    if request.method != "POST":
        return JsonResponse({"reply": "Invalid request method."}, status=405)

    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
        message = payload.get("message", "").strip()
    except Exception:
        return JsonResponse({"reply": "Sorry — I couldn't read your message."}, status=400)

    if not message:
        return JsonResponse({"reply": "Please type a question about a university, courses, or rankings."})

    msg_lower = message.lower()

    # Example: top universities fallback
    if "top" in msg_lower and "college" in msg_lower or "university" in msg_lower:
        top_list = ["PSG College of Technology", "IIT Bombay", "IIT Delhi", "MIT", "Harvard University"]
        return JsonResponse({"reply": "<br>".join([f"{i+1}. {escape(name)}" for i, name in enumerate(top_list)])})

    # Example: single university lookup (replace with your DB)
    if "psg college of technology" in msg_lower:
        reply = ("🎓 <strong>PSG College of Technology</strong><br>"
                 "📍 Location: Coimbatore, India<br>"
                 "🏆 Rank: 12 (National)<br>"
                 "🎓 Programs: UG, PG, PhD<br>"
                 "⭐ Highlights: Known for engineering and technology programs.")
        return JsonResponse({"reply": reply})

    # Wikipedia fallback
    try:
        search_url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "opensearch",
            "search": message,
            "limit": 1,
            "namespace": 0,
            "format": "json"
        }
        r = requests.get(search_url, params=params, timeout=5)
        res = r.json()
        if len(res) > 1 and res[1]:
            title = res[1][0]
            summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(title)}"
            r2 = requests.get(summary_url, timeout=5)
            if r2.status_code == 200:
                j = r2.json()
                desc = j.get("extract", "")
                return JsonResponse({"reply": f"<strong>{escape(title)}</strong><br>{escape(desc[:700])}"})
    except Exception:
        pass

    return JsonResponse({"reply": "Sorry, I couldn't find that university. Try another name."})


from django.shortcuts import render, redirect
from .models import Question, Option, UserAnswer
from uuid import uuid4


def mbti_test(request):
    questions = Question.objects.all()
    return render(request, "university/test.html", {"questions": questions})


# at top of views.py add/import
from .models import Question, Option, UserAnswer, MBTIResult
from django.utils import timezone

# Replace your submit_mbti function with this:
def submit_mbti(request):
    if request.method == "POST":
        session_id = str(uuid4())

        # Save answers
        for qid, oid in request.POST.items():
            if qid.startswith("q"):
                q_id_num = qid[1:]
                try:
                    question = Question.objects.get(id=int(q_id_num))
                    option = Option.objects.get(id=int(oid))
                    UserAnswer.objects.create(
                        session_id=session_id,
                        question=question,
                        option=option,
                    )
                except Exception:
                    continue

        # Compute scores from saved answers
        answers = UserAnswer.objects.filter(session_id=session_id)
        score = {"E":0, "I":0, "S":0, "N":0, "T":0, "F":0, "J":0, "P":0}

        for ans in answers:
            val = (ans.option.value or "").upper()
            if val in score:
                score[val] += 1

        # Build MBTI
        mbti = ""
        mbti += "E" if score["E"] >= score["I"] else "I"
        mbti += "S" if score["S"] >= score["N"] else "N"
        mbti += "T" if score["T"] >= score["F"] else "F"
        mbti += "J" if score["J"] >= score["P"] else "P"

        # Optional: student name
        student_name = request.POST.get("student_name") or None

        # Print console statement before storing
        print(f"📊 Storing MBTI Result - Session: {session_id}, Name: {student_name}, Type: {mbti}, Scores: {score}")

        # Save final result
        MBTIResult.objects.create(
            session_id=session_id,
            student_name=student_name,
            mbti_type=mbti,
            scores=score,
            created_at=timezone.now()
        )

        # 🔥 Correct redirect
        return redirect(f"/mbti/result/?session={session_id}")

    return redirect("mbti_test")



# add imports at top (if not already)
from django.contrib.auth.decorators import login_required
import csv
from django.http import StreamingHttpResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO

# Admin: list results
@login_required
def admin_mbti_results(request):
    results = MBTIResult.objects.all().order_by('-created_at')
    return render(request, "university/mbti_results.html", {"results": results})

# Admin: view single result (by id)
@login_required
def admin_mbti_result_detail(request, result_id):
    result = MBTIResult.objects.get(id=result_id)
    # fetch user's answers for that session
    answers = UserAnswer.objects.filter(session_id=result.session_id).select_related('question', 'option')
    return render(request, "university/mbti_result_detail.html", {
        "result": result,
        "answers": answers
    })

# Admin: analytics
@login_required
def admin_mbti_analytics(request):
    # MBTI type distribution
    from django.db.models import Count
    type_counts = MBTIResult.objects.values('mbti_type').annotate(count=Count('mbti_type')).order_by('-count')
    # E/I, S/N, T/F, J/P aggregates
    totals = {"E":0,"I":0,"S":0,"N":0,"T":0,"F":0,"J":0,"P":0}
    for r in MBTIResult.objects.all():
        for k,v in r.scores.items():
            if k in totals:
                totals[k] += v

    # Build chart data
    type_labels = [t['mbti_type'] for t in type_counts]
    type_values = [t['count'] for t in type_counts]

    return render(request, "university/mbti_analytics.html", {
        "type_labels": type_labels,
        "type_values": type_values,
        "totals": totals
    })


def upload_mbti_questions(request):
    if request.method == "POST":
        file = request.FILES.get("file")

        if not file:
            messages.error(request, "No file selected")
            return redirect("upload_mbti_questions")

        ext = file.name.split(".")[-1].lower()

        try:
            if ext == "csv":
                df = pd.read_csv(file)
            elif ext in ["xlsx", "xls"]:
                df = pd.read_excel(file)
            else:
                messages.error(request, "Upload CSV or Excel only.")
                return redirect("upload_mbti_questions")

            if "question" not in df.columns:
                messages.error(request, "Missing column: 'question'")
                return redirect("upload_mbti_questions")

            for _, row in df.iterrows():
                q_text = str(row["question"]).strip()
                if not q_text:
                    continue

                question = Question.objects.create(text=q_text)

                # Detect dynamic option columns
                col_list = list(df.columns)

                # Example: option_1, value_1, option_2, value_2...
                option_cols = [c for c in col_list if c.startswith("option_")]
                option_nums = [int(c.split("_")[1]) for c in option_cols]

                for num in sorted(option_nums):
                    opt_col = f"option_{num}"
                    val_col = f"value_{num}"

                    if opt_col in df.columns and val_col in df.columns:
                        opt_text = str(row[opt_col]).strip()
                        opt_val = str(row[val_col]).strip()

                        if opt_text:
                            Option.objects.create(
                                question=question,
                                text=opt_text,
                                value=opt_val
                            )

            messages.success(request, "Questions uploaded successfully!")
            return redirect("admin_mbti_dashboard")

        except Exception as e:
            print("UPLOAD ERROR:", e)
            messages.error(request, "Something went wrong during upload.")
            return redirect("upload_mbti_questions")

    return render(request, "university/upload_mbti_questions.html")


# Admin: export CSV
@login_required
def export_mbti_results_csv(request):
    qs = MBTIResult.objects.all().order_by('-created_at')

    # streaming CSV
    def generate():
        yield "session_id,student_name,mbti_type,created_at,scores\n"
        for r in qs:
            yield f"{r.session_id},{(r.student_name or '')},{r.mbti_type},{r.created_at.isoformat()},{json.dumps(r.scores)}\n"

    response = StreamingHttpResponse(generate(), content_type="text/csv")
    response['Content-Disposition'] = 'attachment; filename="mbti_results.csv"'
    return response

# Admin: export PDF (simple list)
@login_required
def export_mbti_results_pdf(request):
    qs = MBTIResult.objects.all().order_by('-created_at')
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    y = 750
    p.setFont("Helvetica-Bold", 14)
    p.drawString(200, y, "MBTI Results")
    y -= 30
    p.setFont("Helvetica", 10)
    for r in qs:
        p.drawString(40, y, f"{r.created_at.strftime('%Y-%m-%d')} - {r.student_name or 'Anonymous'} - {r.mbti_type} - {r.session_id}")
        y -= 14
        if y < 60:
            p.showPage()
            y = 750
            p.setFont("Helvetica", 10)
    p.save()
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="mbti_results.pdf"'
    return response


def mbti_result(request):
    session_id = request.GET.get("session")
    answers = UserAnswer.objects.filter(session_id=session_id)

    # Scoring
    score = {"E":0, "I":0, "S":0, "N":0, "T":0, "F":0, "J":0, "P":0}

    for ans in answers:
        score[ans.option.value] += 1

    # Build MBTI result
    mbti = ""
    mbti += "E" if score["E"] >= score["I"] else "I"
    mbti += "S" if score["S"] >= score["N"] else "N"
    mbti += "T" if score["T"] >= score["F"] else "F"
    mbti += "J" if score["J"] >= score["P"] else "P"

    return render(request, "university/result.html", {
        "result": mbti,
        "score": score
    })

@login_required
def delete_mbti_result(request, result_id):
    MBTIResult.objects.filter(id=result_id).delete()
    messages.success(request, "Result deleted.")
    return redirect("admin_mbti_results")

from django.shortcuts import render, redirect, get_object_or_404
from .models import Question, Option

# ==========================
#   ADMIN DASHBOARD (LIST)
# ==========================
def admin_mbti_dashboard(request):
    questions = Question.objects.all()
    return render(request, "university/admin_mbti_dashboard.html", {"questions": questions})


# ==========================
#   ADD QUESTION
# ==========================
def add_question(request):
    if request.method == "POST":
        q_text = request.POST.get("question")
        question = Question.objects.create(text=q_text)

        option_texts = request.POST.getlist("options[]")
        option_values = request.POST.getlist("values[]")

        for opt_text, opt_value in zip(option_texts, option_values):
            if opt_text.strip():
                Option.objects.create(
                    text=opt_text.strip(),
                    value=opt_value.strip(),
                    question=question
                )

        return redirect("admin_mbti_dashboard")

    return render(request, "university/add_question.html")


# ==========================
#   EDIT QUESTION
# ==========================
def edit_question(request, question_id):
    q = get_object_or_404(Question, id=question_id)

    if request.method == "POST":
        q.text = request.POST.get("question")
        q.save()

        q.options.all().delete()

        option_texts = request.POST.getlist("options[]")
        option_values = request.POST.getlist("values[]")

        for opt_text, opt_value in zip(option_texts, option_values):
            if opt_text.strip():
                Option.objects.create(
                    question=q,
                    text=opt_text.strip(),
                    value=opt_value.strip()
                )

        return redirect("admin_mbti_dashboard")

    return render(request, "university/edit_question.html", {"question": q})


# ==========================
#   DELETE QUESTION
# ==========================
def delete_question(request, question_id):
    q = get_object_or_404(Question, id=question_id)
    q.delete()
    return redirect("admin_mbti_dashboard")


from django.shortcuts import render, redirect
from App.forms import SignupForm
from App.mongo_utils import student_collection   # make sure this exists
import hashlib


def student_signup(request):
    if request.method == "POST":
        form = SignupForm(request.POST)

        if form.is_valid():
            name = form.cleaned_data["name"]
            username = form.cleaned_data["username"]
            email = form.cleaned_data["email"]
            phone = form.cleaned_data["phone"]
            city = form.cleaned_data["city"]
            country = form.cleaned_data["country"]
            dob = form.cleaned_data["dob"]
            password = form.cleaned_data["password"]
            confirm_password = form.cleaned_data["confirm_password"]

            # ---------------------------
            # 1. PASSWORD MATCH CHECK
            # ---------------------------
            if password != confirm_password:
                return render(request, "university/student_signup.html", {
                    "form": form,
                    "error": "Passwords do not match!",
                })

            # ---------------------------
            # 2. CHECK IF USERNAME EXISTS
            # ---------------------------
            existing_user = student_collection.find_one({"username": username})
            if existing_user:
                return render(request, "university/student_signup.html", {
                    "form": form,
                    "error": "Username already exists. Try another.",
                })

            # ---------------------------
            # 3. CHECK IF EMAIL EXISTS
            # ---------------------------
            existing_email = student_collection.find_one({"email": email})
            if existing_email:
                return render(request, "university/student_signup.html", {
                    "form": form,
                    "error": "Email already registered.",
                })

            # ---------------------------
            # 4. HASH PASSWORD
            # ---------------------------
            hashed_password = hashlib.sha256(password.encode()).hexdigest()

            # ---------------------------
            # 5. INSERT STUDENT INTO MONGO
            # ---------------------------
            student_collection.insert_one({
                "name": name,
                "username": username,
                "email": email,
                "phone": phone,
                "city": city,
                "country": country,
                "dob": str(dob),
                "password": hashed_password,
            })

            # ---------------------------
            # 6. REDIRECT TO LOGIN
            # ---------------------------
            return redirect("student_login")

    else:
        form = SignupForm()

    return render(request, "university/student_signup.html", {"form": form})

from django.shortcuts import render, redirect
from App.forms import LoginForm
from App.mongo_utils import student_collection
import hashlib


def student_login(request):
    if request.method == "POST":
        form = LoginForm(request.POST)

        if form.is_valid():
            username = form.cleaned_data["username"]
            password = form.cleaned_data["password"]

            # ----------------------------
            # 1. FIND USER IN MONGO
            # ----------------------------
            student = student_collection.find_one({"username": username})

            if not student:
                return render(request, "university/student_login.html", {
                    "form": form,
                    "error": "Invalid username!"
                })

            # ----------------------------
            # 2. CHECK PASSWORD
            # ----------------------------
            hashed_password = hashlib.sha256(password.encode()).hexdigest()

            if student["password"] != hashed_password:
                return render(request, "university/student_login.html", {
                    "form": form,
                    "error": "Incorrect password!"
                })

            # ----------------------------
            # 3. STORE SESSION
            # ----------------------------
            request.session["student_id"] = str(student["_id"])
            request.session["student_username"] = student["username"]

            # ----------------------------
            # 4. REDIRECT AFTER LOGIN
            # ----------------------------
            return redirect("student_dashboard")  # You will create this page next

    else:
        form = LoginForm()

    return render(request, "university/student_login.html", {"form": form})

def student_dashboard(request):
    if "student_id" not in request.session:
        return redirect("student_login")

    return render(request, "university/student_dashboard.html", {
        "username": request.session.get("student_username")
    })


def mbti_test(request):
    questions = Question.objects.all()
    return render(request, "university/test.html", {"questions": questions})

@login_required
def student_mbti_results(request):
    student_id = request.session.get("student_id")
    results = MBTIResult.objects.filter(student_name__exact=student_id).order_by('-created_at')
    return render(request, "university/student_mbti_results.html", {"results": results})


def admin_students(request):
    search = request.GET.get("search", "")

    if search:
        students = student_collection.find({
            "$or": [
                {"name": {"$regex": search, "$options": "i"}},
                {"username": {"$regex": search, "$options": "i"}},
                {"email": {"$regex": search, "$options": "i"}},
            ]
        })
    else:
        students = student_collection.find()

    return render(request, "admin/students_list.html", {
        "students": students,
        "search": search
    })
def admin_student_detail(request, student_id):
    student = student_collection.find_one({"_id": ObjectId(student_id)})

    if not student:
        return HttpResponse("Student not found")

    # Fetch MBTI results for this student
    mbti_history = MBTIResult.objects.filter(student_name=student.get("name")).order_by("-created_at")

    return render(request, "admin/student_detail.html", {
        "student": student,
        "mbti_history": mbti_history
    })

def admin_student_delete(request, student_id):
    student_collection.delete_one({"_id": ObjectId(student_id)})
    return redirect("admin_students")

def admin_students_export_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = "attachment; filename=students.csv"

    writer = csv.writer(response)
    writer.writerow(["Name", "Username", "Email", "Phone", "City", "Country"])

    for s in student_collection.find():
        writer.writerow([
            s.get("name", ""),
            s.get("username", ""),
            s.get("email", ""),
            s.get("phone", ""),
            s.get("city", ""),
            s.get("country", ""),
        ])

    return response

def students_list(request):
    students = MBTIResult.objects.all().order_by("-created_at")
    return render(request, "students_list.html", {"students": students})


# TEST ENDPOINT - Add University without authentication (for curl testing)
@csrf_exempt
def test_add_university(request):
    if request.method == "POST":
        data = {
            "UNIVERSITY": request.POST.get("UNIVERSITY"),
            "ABOUT": request.POST.get("ABOUT"),
            "FACULTY_STAFF": request.POST.get("FACULTY_STAFF"),
            "FEES": request.POST.get("FEES"),
            "GLOBAL_RANKING": request.POST.get("GLOBAL_RANKING"),
            "INTERNATIONAL_STUDENTS": request.POST.get("INTERNATIONAL_STUDENTS"),
            "LAST_UPDATED": datetime.now(),
            "PG_PROGRAMS": request.POST.get("PG_PROGRAMS"),
            "PHD_PROGRAMS": request.POST.get("PHD_PROGRAMS"),
            "SCHOLARSHIPS": request.POST.get("SCHOLARSHIPS"),
            "STUDENT_GENDER_RATIO": request.POST.get("STUDENT_GENDER_RATIO"),
            "UG_PROGRAMS": request.POST.get("UG_PROGRAMS"),
        }
        
        # Print all university data before storing
        print(f"\n{'='*60}")
        print(f"🏛️  ADDING NEW UNIVERSITY: {data.get('UNIVERSITY')}")
        print(f"{'='*60}")
        print(f"📖 ABOUT: {data.get('ABOUT')}")
        print(f"👥 FACULTY_STAFF: {data.get('FACULTY_STAFF')}")
        print(f"💰 FEES: {data.get('FEES')}")
        print(f"🏆 GLOBAL_RANKING: {data.get('GLOBAL_RANKING')}")
        print(f"🌍 INTERNATIONAL_STUDENTS: {data.get('INTERNATIONAL_STUDENTS')}")
        print(f"🎓 UG_PROGRAMS: {data.get('UG_PROGRAMS')}")
        print(f"📚 PG_PROGRAMS: {data.get('PG_PROGRAMS')}")
        print(f"🔬 PHD_PROGRAMS: {data.get('PHD_PROGRAMS')}")
        print(f"💵 SCHOLARSHIPS: {data.get('SCHOLARSHIPS')}")
        print(f"⚖️  STUDENT_GENDER_RATIO: {data.get('STUDENT_GENDER_RATIO')}")
        print(f"🕒 LAST_UPDATED: {data.get('LAST_UPDATED')}")
        print(f"{'='*60}\n")
        
        collection.insert_one(data)
        return JsonResponse({"status": "success", "message": f"University '{data.get('UNIVERSITY')}' added successfully!"})
    
    return JsonResponse({"status": "error", "message": "Only POST method allowed"}, status=405)


# TEST ENDPOINT - Fetch from Gemini and store (for curl testing)
@csrf_exempt
def test_fetch_gemini(request):
    if request.method == "POST":
        university_name = request.POST.get("university_name", "").strip()
        
        if not university_name:
            return JsonResponse({"status": "error", "message": "university_name is required"}, status=400)
        
        print(f"\n{'🔍'*30}")
        print(f"🤖 FETCHING DATA FROM GEMINI AI FOR: {university_name}")
        print(f"{'🔍'*30}\n")
        
        # Fetch from Gemini
        data = fetch_from_gemini(university_name)
        
        if not data:
            print(f"❌ Failed to fetch data from Gemini for: {university_name}\n")
            return JsonResponse({"status": "error", "message": "Failed to fetch data from Gemini AI"}, status=500)
        
        # Print all fetched data before storing
        print(f"\n{'='*70}")
        print(f"🏛️  STORING COMPREHENSIVE UNIVERSITY DATA FROM GEMINI")
        print(f"{'='*70}")
        print(f"🎓 UNIVERSITY: {data.get('UNIVERSITY')}")
        print(f"🌍 COUNTRY: {data.get('COUNTRY')}")
        print(f"📍 LOCATION: {data.get('LOCATION')}")
        print(f"{'='*70}")
        print(f"📖 ABOUT: {data.get('ABOUT')}")
        print(f"� SUMMARY: {data.get('SUMMARY')}")
        print(f"{'='*70}")
        print(f"🎓 UG_PROGRAMS: {data.get('UG_PROGRAMS')}")
        print(f"📚 PG_PROGRAMS: {data.get('PG_PROGRAMS')}")
        print(f"🔬 PHD_PROGRAMS: {data.get('PHD_PROGRAMS')}")
        print(f"{'='*70}")
        print(f"💰 FEES (JSON): {data.get('FEES')}")
        print(f"💵 SCHOLARSHIPS: {data.get('SCHOLARSHIPS')}")
        print(f"{'='*70}")
        print(f"👥 FACULTY_STAFF: {data.get('FACULTY_STAFF')}")
        print(f"� INTERNATIONAL_STUDENTS: {data.get('INTERNATIONAL_STUDENTS')}")
        print(f"⚖️  STUDENT_GENDER_RATIO (JSON): {data.get('STUDENT_GENDER_RATIO')}")
        print(f"{'='*70}")
        print(f"🏆 GLOBAL_RANKING: {data.get('GLOBAL_RANKING')}")
        print(f"🏢 DEPARTMENTS: {data.get('DEPARTMENTS')}")
        print(f"{'='*70}")
        print(f"� STUDENT_STATISTICS (JSON):")
        print(f"   {data.get('STUDENT_STATISTICS')}")
        print(f"{'='*70}")
        print(f"📋 ADDITIONAL_DETAILS (JSON):")
        print(f"   {data.get('ADDITIONAL_DETAILS')}")
        print(f"{'='*70}")
        print(f"🔗 SOURCES: {data.get('SOURCES')}")
        print(f"🕒 LAST_UPDATED: {data.get('LAST_UPDATED')}")
        print(f"{'='*70}\n")
        
        # Store in MongoDB
        collection.insert_one(data)
        
        print(f"✅ Successfully stored {university_name} in database!\n")
        
        return JsonResponse({
            "status": "success", 
            "message": f"University '{data.get('UNIVERSITY')}' fetched from Gemini and stored successfully!",
            "data": {k: str(v) for k, v in data.items() if k != '_id'}
        })
    
    return JsonResponse({"status": "error", "message": "Only POST method allowed"}, status=405)
