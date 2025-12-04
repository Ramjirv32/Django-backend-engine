from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from pymongo import MongoClient
from datetime import datetime, timedelta
import google.generativeai as genai
import csv
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# =========================
# Gemini AI setup
# =========================
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel("gemini-2.0-flash")

# =========================
# MongoDB setup
# =========================
client = MongoClient("mongodb://localhost:27017")
db = client["University"]
collection = db["University_Data"]

# =========================
# Helper Functions
# =========================
def is_outdated(last_updated):
    if not last_updated:
        return True
    return datetime.now() - last_updated > timedelta(days=7)

def fetch_from_gemini(university_name):
    prompt = f"""
    Provide structured details for university: {university_name}
    Output format (no markdown):
    UNIVERSITY: 
    ABOUT:
    UG PROGRAMS:
    PG PROGRAMS:
    PHD PROGRAMS:
    FEES:
    SCHOLARSHIPS:
    STUDENT GENDER RATIO:
    FACULTY STAFF:
    INTERNATIONAL STUDENTS:
    GLOBAL RANKING:
    """

    try:
        response = model.generate_content(prompt)
        text = response.text.strip().split("\n")
        data = {}

        for line in text:
            if ":" in line:
                key, val = line.split(":", 1)
                data[key.strip().upper()] = val.strip()

        data["LAST_UPDATED"] = datetime.now()
        return data

    except Exception as e:
        print("Gemini error:", e)
        return None


def get_from_db(university_name):
    return collection.find_one({
        "UNIVERSITY": {"$regex": f"^{university_name}$", "$options": "i"}
    })


def save_to_db(data):
    collection.update_one(
        {"UNIVERSITY": data["UNIVERSITY"]},
        {"$set": data},
        upsert=True
    )


# =========================
# Views
# =========================
def home(request):
    history = collection.find().sort("LAST_UPDATED", -1).limit(10)
    history_list = [h["UNIVERSITY"] for h in history]
    return render(request, "university/home.html", {"history": history_list})


def search_university(request):
    uni_name = request.GET.get("university_name", "").strip()

    if not uni_name:
        return JsonResponse({"error": "No university name provided"}, status=400)

    record = get_from_db(uni_name)

    if not record or is_outdated(record.get("LAST_UPDATED")):
        data = fetch_from_gemini(uni_name)
        if not data:
            return JsonResponse({"error": "Unable to fetch data"}, status=500)

        save_to_db(data)
        record = data
    else:
        record["_id"] = str(record["_id"])

    for k, v in record.items():
        if isinstance(v, datetime):
            record[k] = v.strftime("%Y-%m-%d %H:%M:%S")

    return JsonResponse(record)


def all_colleges(request):
    universities = list(collection.find({}, {"_id": 0, "UNIVERSITY": 1}))
    names = [u["UNIVERSITY"] for u in universities]
    return render(request, "university/all_colleges.html", {"universities": names})


def export_universities_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="universities.csv"'

    writer = csv.writer(response)
    writer.writerow(['University Name'])

    for uni in collection.find({}, {"_id": 0, "UNIVERSITY": 1}):
        writer.writerow([uni.get("UNIVERSITY", "")])

    return response


def export_universities_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="universities.pdf"'

    p = canvas.Canvas(response, pagesize=letter)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(200, 770, "List of Universities")
    p.setFont("Helvetica", 12)

    y = 740
    for uni in collection.find({}, {"_id": 0, "UNIVERSITY": 1}):
        p.drawString(100, y, f"- {uni.get('UNIVERSITY', '')}")
        y -= 20
        if y < 50:
            p.showPage()
            p.setFont("Helvetica", 12)
            y = 750

    p.save()
    return response

student_collection = db["students"]