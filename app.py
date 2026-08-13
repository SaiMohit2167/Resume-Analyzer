import os
from flask import Flask, render_template, request
from parser.resume_parser import extract_text
from analyzer.resume_extractor import extract_name, extract_email, extract_phone
from analyzer.skill_extractor import extract_skills
from analyzer.education_extractor import extract_education
from analyzer.experience_extractor import extract_experience
from analyzer.project_extractor import extract_projects
from analyzer.ats_engine import calculate_ats_score
from analyzer.feedback_engine import generate_feedback

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":

        file = request.files.get("resume")

        if file:
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
            file.save(filepath)

            resume_text = extract_text(filepath)


            # Get selected job role
            job_role = request.form.get("job_role")

            # Extract Resume Information
            name = extract_name(resume_text)
            email = extract_email(resume_text)
            phone = extract_phone(resume_text)

            skills = extract_skills(resume_text)
            education = extract_education(resume_text)
            experience = extract_experience(resume_text)
            projects = extract_projects(resume_text)
            print("Name:", name)
            print("Email:", email)
            print("Phone:", phone)
            print("Job Role:", job_role)
            print("Skills:", skills)

            # ATS Score
            ats_result = calculate_ats_score(skills, job_role)

            # AI Feedback
            feedback = generate_feedback(ats_result)

            # Resume Score (Out of 100)
            resume_score = 0

            if name:
                resume_score += 10

            if email:
                resume_score += 10

            if phone:
                resume_score += 10

            if skills:
                resume_score += 20

            if education:
                resume_score += 15

            if experience:
                resume_score += 15

            if projects:
                resume_score += 10

            # Add ATS contribution
            resume_score += int(ats_result["score"] * 0.10)

            if resume_score > 100:
                resume_score = 100
            return render_template(
                "results.html",

                name=name,
                email=email,
                phone=phone,

                job_role=job_role,

                skills=skills,
                education=education,
                experience=experience,
                projects=projects,
                resume_score=resume_score,
                ats_score=ats_result["score"],
                matched_skills=ats_result["matched_skills"],
                missing_skills=ats_result["missing_skills"],

                feedback=feedback
            )

    return render_template("upload.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/results")
def results():
    return render_template("results.html")

if __name__ == "__main__":
    app.run(debug=True)