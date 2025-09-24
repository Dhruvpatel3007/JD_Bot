import os
import re
from django.shortcuts import render
from django.conf import settings
from .models import JobDescription
import google.generativeai as genai

# Configure Gemini API
genai.configure(api_key=settings.GENERATIVE_AI_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

# Mapping of job role (dropdown text) → template filename
ROLE_FILE_MAP = {
    "Software Developer / Engineer": "Software_Developer_Engineer.txt",
    "Web Developer": "Web_Developer.txt",
    "Mobile App Developer": "Mobile_App_Developer.txt",
    "Cloud Engineer (AWS/Azure/GCP)": "Cloud_Engineer_AWS_Azure_GCP.txt",
    "Network Engineer": "Network_Engineer.txt",
    "Data Analyst": "Data_Analyst.txt",
    "Business Analyst": "Business_Analyst.txt",
    "Data Scientist": "Data_Scientist.txt",
    "Machine Learning Engineer": "Machine_Learning_Engineer.txt",
    "AI/ML Engineer": "AI_ML_Engineer.txt",
    "RPA Developer": "RPA_Developer.txt",
    "Marketing Manager": "Marketing_Manager.txt",
    "Technical Engineer": "Technical_Engineer.txt",
}

ALLOWED_ROLES = list(ROLE_FILE_MAP.keys())

# Unique keywords/aliases for each role
ROLE_KEYWORDS = {
    "Software Developer / Engineer": ["software developer", "software engineer"],
    "Web Developer": ["web developer"],
    "Mobile App Developer": ["mobile developer", "app developer"],
    "Cloud Engineer (AWS/Azure/GCP)": [
        "cloud engineer", "aws engineer", "azure engineer", "gcp engineer"
    ],
    "Network Engineer": ["network engineer"],
    "Data Analyst": ["data analyst"],
    "Business Analyst": ["business analyst"],
    "Data Scientist": ["data scientist"],
    "Machine Learning Engineer": ["machine learning engineer"],
    "AI/ML Engineer": ["ai engineer", "ml engineer", "ai ml engineer"],
    "RPA Developer": ["rpa developer"],
    "Marketing Manager": ["marketing manager"],
    "Technical Engineer": ["technical engineer"],
}


# Helper: load template by role
def load_jd_template(job_role):
    filename = ROLE_FILE_MAP.get(job_role)
    if not filename:
        return None
    path = os.path.join(settings.BASE_DIR, "JD", filename)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


# Normalize text
def normalize_text(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)  # non-alphanum → space
    text = re.sub(r"\s+", " ", text).strip()
    return text


# Check for conflicting job roles in requirements
def contains_other_roles(requirements, selected_role):
    clean_req = normalize_text(requirements)

    for role, keywords in ROLE_KEYWORDS.items():
        if role == selected_role:
            continue
        for phrase in keywords:
            phrase_clean = normalize_text(phrase)
            if f" {phrase_clean} " in f" {clean_req} ":
                return role  # conflicting role detected
    return None


# Main JD generation view
def generate_jd(request):
    jd_text = None
    jd_id = None

    if request.method == "POST":
        role = request.POST.get("job_role")
        experience = request.POST.get("experience")
        requirements = request.POST.get("requirements")

        template = load_jd_template(role)

        if not template:
            jd_text = f"No details available for this job role: {role}"
        else:
            # Python pre-check
            invalid_role = contains_other_roles(requirements, role)
            if invalid_role:
                jd_text = (
                    f" You have not selected this role or this role is not in the system: {invalid_role}"
                )
            else:
                try:
                    # Strict Gemini prompt with guardrails
                    prompt = f"""
You are a strict HR assistant.

IMPORTANT RULES:
1. Only generate a Job Description for the role: **{role}**.
2. If the requirements mention any other job role (like Business Analyst, Data Scientist, Developer, Engineer, etc.)
   that is different from **{role}**, then do NOT generate a Job Description.
3. In that case, strictly respond with:
   " This job role is not available in the system."
4. Always end the JD with YAhhooooooooo!
Here is the template for the role {role}:

{template}

Experience: {experience}
Candidate requirements:
{requirements}
"""

                    # Call Gemini
                    response = model.generate_content(prompt)
                    jd_text = response.text

                    # Save JD in DB
                    jd = JobDescription.objects.create(
                        role=role,
                        experience=experience,
                        requirements=requirements,
                        generated_jd=jd_text,
                    )
                    jd_id = jd.id

                except Exception as e:
                    jd_text = f"Error: {str(e)}"

    return render(
        request,
        "jdapp/generate_jd.html",
        {"jd_text": jd_text, "jd_id": jd_id},
    )