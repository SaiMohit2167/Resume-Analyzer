"""
app.py — Smart Resume Analyzer
Flask application — production-ready for Vercel serverless deployment.
"""
import json
import os
import shutil
import tempfile
from datetime import datetime
from urllib.parse import urlparse

from flask import Flask, flash, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename

from analyzer.ats_engine import calculate_ats_score
from analyzer.education_extractor import extract_education
from analyzer.experience_extractor import extract_experience
from analyzer.feedback_engine import generate_feedback
from analyzer.project_extractor import extract_projects
from analyzer.resume_extractor import (
    extract_certifications,
    extract_email,
    extract_github,
    extract_languages,
    extract_linkedin,
    extract_name,
    extract_phone,
)
from analyzer.skill_extractor import extract_skills
from database.db import (
    delete_analysis,
    get_all_analyses,
    get_analysis,
    get_latest_analysis,
    get_recent_analyses,
    get_stats,
    init_db,
    save_analysis,
    sync_analyses,
)
from parser.resume_parser import extract_text

app = Flask(__name__)

# ─── Secret key ───────────────────────────────────────────────────────────────
# Read from environment. On Vercel, set SECRET_KEY in Project → Settings →
# Environment Variables. We defer the hard failure to the first request so
# the module can always be imported (Vercel cold-start requirement).
_secret = os.environ.get("SECRET_KEY", "")
if not _secret:
    import secrets as _secrets_mod
    _secret = _secrets_mod.token_hex(32)   # random per cold-start — sessions won't survive restarts
    print(
        "[WARNING] SECRET_KEY env var is not set. "
        "Sessions will be invalidated on every cold start. "
        "Set SECRET_KEY in your Vercel project environment variables.",
        flush=True,
    )
app.secret_key = _secret
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB

# ─── Initialization ───────────────────────────────────────────────────────────
try:
    init_db()
except Exception as e:
    print(f"[DB Init Warning] Could not initialize database: {e}")

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
# MIME types allowed — mapped to extension for double-check
ALLOWED_MIME_TYPES = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
}
JOB_ROLES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datasets", "job_roles.json")


def load_job_roles():
    """Return the list of available job role names from the dataset."""
    try:
        with open(JOB_ROLES_PATH, "r", encoding="utf-8") as f:
            return list(json.load(f).keys())
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def is_safe_url(url: str) -> bool:
    """Return True only if the URL scheme is http or https."""
    if not url:
        return False
    try:
        scheme = urlparse(url).scheme.lower()
        return scheme in ("http", "https")
    except Exception:
        return False


def sanitize_url(url: str) -> str:
    """Return the URL if safe, otherwise prepend https://. Rejects javascript: and data: URIs."""
    if not url:
        return ""
    if is_safe_url(url):
        return url
    # No scheme at all — prepend https
    if "://" not in url:
        candidate = "https://" + url
        if is_safe_url(candidate):
            return candidate
    # Anything else (javascript:, data:, etc.) is dropped
    return ""


def build_chart_data(name, resume_score, ats_result):
    """Serialize chart data for the results & dashboard pages."""
    return json.dumps({
        "atsScore": ats_result["score"],
        "resumeScore": resume_score,
        "breakdown": ats_result.get("breakdown", {}),
        "matchedCount": len(ats_result.get("matched_skills", [])),
        "missingCount": len(ats_result.get("missing_skills", [])),
    })


# ─── Error handlers ───────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, message="Page not found."), 404


@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500, message="Something went wrong. Please try again."), 500


@app.errorhandler(413)
def too_large(e):
    return render_template("error.html", code=413, message="File too large. Maximum size is 5 MB."), 413


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def home():
    return render_template("index.html", stats=get_stats())


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        file = request.files.get("resume")
        job_role = request.form.get("job_role", "").strip()

        # ── Basic input validation ─────────────────────────────────────────
        if not file or not file.filename:
            flash("Please select a resume file to upload.", "danger")
            return redirect(url_for("upload"))
        if not job_role:
            flash("Please select a target job role.", "warning")
            return redirect(url_for("upload"))

        # ── Sanitize filename to prevent path traversal ────────────────────
        safe_name = secure_filename(file.filename)
        if not safe_name:
            flash("Invalid filename. Please rename your file and try again.", "danger")
            return redirect(url_for("upload"))

        ext = os.path.splitext(safe_name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            flash("Unsupported file format. Please upload a PDF or DOCX file.", "danger")
            return redirect(url_for("upload"))

        # ── MIME type validation via magic bytes ───────────────────────────
        header = file.read(4)
        file.seek(0)
        is_pdf  = header[:4] == b"%PDF"
        is_docx = header[:2] == b"PK"  # ZIP-based (DOCX) magic bytes
        if ext == ".pdf" and not is_pdf:
            flash("The uploaded file does not appear to be a valid PDF.", "danger")
            return redirect(url_for("upload"))
        if ext == ".docx" and not is_docx:
            flash("The uploaded file does not appear to be a valid DOCX.", "danger")
            return redirect(url_for("upload"))

        # ── Save to temp dir and process — always clean up ─────────────────
        temp_dir = tempfile.mkdtemp(prefix="resume_upload_")
        filepath = os.path.join(temp_dir, safe_name)
        try:
            file.save(filepath)
            resume_text = extract_text(filepath)
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

        if not resume_text or not resume_text.strip():
            flash("Could not extract text from the file. Please try a different resume.", "danger")
            return redirect(url_for("upload"))

        # ── Run analysis pipeline with full error boundary ─────────────────
        try:
            name        = extract_name(resume_text)
            email       = extract_email(resume_text)
            phone       = extract_phone(resume_text)
            github_url  = sanitize_url(extract_github(resume_text))
            linkedin_url = sanitize_url(extract_linkedin(resume_text))

            skills        = extract_skills(resume_text)
            education     = extract_education(resume_text)
            experience    = extract_experience(resume_text)
            projects      = extract_projects(resume_text)
            certifications = extract_certifications(resume_text)
            languages     = extract_languages(resume_text)

            # ── ATS score ─────────────────────────────────────────────────
            ats_result = calculate_ats_score(
                resume_text, skills, job_role,
                name=name, email=email, phone=phone,
                education=education, experience=experience,
                projects=projects, certifications=certifications,
            )

            # ── Resume score (out of 100) ──────────────────────────────────
            resume_score = 0
            resume_score += 10 if name else 0
            resume_score += 10 if email else 0
            resume_score += 10 if phone else 0
            resume_score += 20 if skills else 0
            resume_score += 15 if education else 0
            resume_score += 15 if experience else 0
            resume_score += 10 if projects else 0
            resume_score += int(ats_result["score"] * 0.10)
            resume_score = min(resume_score, 100)

            # ── Feedback ──────────────────────────────────────────────────
            feedback_data = generate_feedback(
                ats_result, resume_score,
                name, email, phone, github_url, linkedin_url,
                skills, education, experience, projects, certifications,
                job_role,
            )
            feedback  = feedback_data["feedback"]
            strengths = feedback_data["strengths"]
            weaknesses = feedback_data["weaknesses"]

            # ── Persist to database ────────────────────────────────────────
            uploaded_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            analysis_id = save_analysis(
                candidate_name=name, email=email, phone=phone,
                github_url=github_url, linkedin_url=linkedin_url,
                job_role=job_role, filename=safe_name,
                skills=skills, education=education,
                experience=experience, projects=projects,
                certifications=certifications, languages=languages,
                matched_skills=ats_result["matched_skills"],
                missing_skills=ats_result["missing_skills"],
                ats_score=ats_result["score"], resume_score=resume_score,
                ats_breakdown=ats_result.get("breakdown", {}),
                feedback=feedback, strengths=strengths, weaknesses=weaknesses,
            )
            if not analysis_id:
                raise RuntimeError("Database did not return a valid analysis ID.")

        except Exception as exc:
            app.logger.error("Analysis pipeline error: %s", exc, exc_info=True)
            flash("An unexpected error occurred while analysing your resume. Please try again.", "danger")
            return redirect(url_for("upload"))

        full_record = {
            "id": analysis_id,
            "candidate_name": name,
            "email": email,
            "phone": phone,
            "github_url": github_url,
            "linkedin_url": linkedin_url,
            "job_role": job_role,
            "filename": safe_name,
            "skills": skills,
            "education": education,
            "experience": experience,
            "projects": projects,
            "certifications": certifications,
            "languages": languages,
            "matched_skills": ats_result["matched_skills"],
            "missing_skills": ats_result["missing_skills"],
            "ats_score": ats_result["score"],
            "resume_score": resume_score,
            "ats_breakdown": ats_result.get("breakdown", {}),
            "feedback": feedback,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "uploaded_at": uploaded_at,
        }

        return render_template(
            "results.html",
            not_found=False,
            analysis_id=analysis_id,
            name=name,
            email=email,
            phone=phone,
            github_url=github_url,
            linkedin_url=linkedin_url,
            job_role=job_role,
            skills=skills,
            education=education,
            experience=experience,
            projects=projects,
            certifications=certifications,
            languages=languages,
            resume_score=resume_score,
            ats_score=ats_result["score"],
            matched_skills=ats_result["matched_skills"],
            missing_skills=ats_result["missing_skills"],
            ats_breakdown=ats_result.get("breakdown", {}),
            feedback=feedback,
            strengths=strengths,
            weaknesses=weaknesses,
            uploaded_at=uploaded_at,
            chart_data=build_chart_data(name, resume_score, ats_result),
            record_json=json.dumps(full_record),
        )

    return render_template("upload.html", job_roles=load_job_roles())


@app.route("/results")
def results_index():
    """Redirect to the latest saved analysis, or show the upload page if none exists."""
    latest = get_latest_analysis()
    if latest:
        return redirect(url_for("results", id=latest["id"]))
    flash("No analysis found yet. Upload a resume to get started.", "info")
    return redirect(url_for("upload"))


@app.route("/results/<int:id>")
def results(id):
    """Render a saved analysis report from the database."""
    analysis = get_analysis(id)
    if analysis is None:
        return render_template(
            "results.html",
            not_found=True,
            target_id=id,
        )

    return render_template(
        "results.html",
        not_found=False,
        analysis_id=analysis["id"],
        name=analysis["candidate_name"],
        email=analysis["email"],
        phone=analysis["phone"],
        github_url=analysis["github_url"],
        linkedin_url=analysis["linkedin_url"],
        job_role=analysis["job_role"],
        skills=analysis["skills"],
        education=analysis["education"],
        experience=analysis["experience"],
        projects=analysis["projects"],
        certifications=analysis["certifications"],
        languages=analysis["languages"],
        resume_score=analysis["resume_score"],
        ats_score=analysis["ats_score"],
        matched_skills=analysis["matched_skills"],
        missing_skills=analysis["missing_skills"],
        ats_breakdown=analysis["ats_breakdown"],
        feedback=analysis["feedback"],
        strengths=analysis["strengths"],
        weaknesses=analysis["weaknesses"],
        uploaded_at=analysis["uploaded_at"],
        chart_data=build_chart_data(
            analysis["candidate_name"], analysis["resume_score"],
            {
                "score": analysis["ats_score"],
                "breakdown": analysis["ats_breakdown"],
                "matched_skills": analysis["matched_skills"],
                "missing_skills": analysis["missing_skills"],
            },
        ),
        record_json=json.dumps(analysis),
    )


@app.route("/dashboard")
def dashboard():
    stats = get_stats()
    latest = get_latest_analysis()
    recent = get_recent_analyses(limit=5)

    chart_data = {}
    if latest:
        chart_data = {
            "atsScore": latest["ats_score"],
            "resumeScore": latest["resume_score"],
            "breakdown": latest["ats_breakdown"],
            "matchedCount": len(latest["matched_skills"]),
            "missingCount": len(latest["missing_skills"]),
        }

    return render_template(
        "dashboard.html",
        stats=stats,
        has_analysis=latest is not None,
        analysis_id=latest["id"] if latest else None,
        name=latest["candidate_name"] if latest else "",
        job_role=latest["job_role"] if latest else "",
        skills=latest["skills"] if latest else [],
        ats_score=latest["ats_score"] if latest else 0,
        resume_score=latest["resume_score"] if latest else 0,
        matched_skills=latest["matched_skills"] if latest else [],
        missing_skills=latest["missing_skills"] if latest else [],
        uploaded_at=latest["uploaded_at"] if latest else "",
        recent_analyses=recent,
        chart_data=json.dumps(chart_data),
    )


@app.route("/history")
def history():
    return render_template("history.html", analyses=get_all_analyses())


@app.route("/delete/<int:analysis_id>", methods=["POST"])
def delete(analysis_id):
    success = delete_analysis(analysis_id)
    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return {"status": "success" if success else "error", "id": analysis_id}
    if success:
        flash("Analysis record deleted successfully.", "success")
    else:
        flash("Could not find that record to delete.", "warning")
    return redirect(url_for("history"))


@app.route("/api/sync", methods=["POST"])
def api_sync():
    """
    Sync client localStorage analyses to SQLite database.
    Enables permanent persistence across Vercel serverless restarts.
    """
    # Enforce payload size cap (100 KB) to prevent data flooding
    if request.content_length and request.content_length > 100 * 1024:
        return {"status": "error", "message": "Payload too large."}, 413

    try:
        data = request.get_json(force=True, silent=True) or {}
        if not isinstance(data, dict):
            return {"status": "error", "message": "Invalid payload format."}, 400

        analyses = data.get("analyses", [])
        if not isinstance(analyses, list):
            return {"status": "error", "message": "analyses must be a list."}, 400

        # Cap number of records accepted per request
        analyses = analyses[:50]

        # Validate each record — only accept known string/number fields
        ALLOWED_KEYS = {
            "id", "candidate_name", "email", "phone", "github_url", "linkedin_url",
            "job_role", "filename", "skills", "education", "experience", "projects",
            "certifications", "languages", "matched_skills", "missing_skills",
            "ats_score", "resume_score", "ats_breakdown", "feedback",
            "strengths", "weaknesses", "uploaded_at",
        }
        sanitized = []
        for item in analyses:
            if not isinstance(item, dict):
                continue
            clean = {k: v for k, v in item.items() if k in ALLOWED_KEYS}
            sanitized.append(clean)

        synced_ids = sync_analyses(sanitized)
        all_records = get_all_analyses()
        return {
            "status": "success",
            "synced_count": len(synced_ids),
            "total_records": len(all_records),
            "analyses": all_records,
        }
    except Exception as e:
        app.logger.error("Sync error: %s", e, exc_info=True)
        return {"status": "error", "message": "Sync failed."}, 500


@app.route("/api/analyses", methods=["GET"])
def api_get_analyses():
    """Return all stored analyses as JSON."""
    return {"status": "success", "analyses": get_all_analyses()}


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "General Inquiry")
        message = request.form.get("message", "").strip()

        if not name or not email or not message:
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("contact"))

        # No backend mail service configured — acknowledge the submission.
        flash(f"Thank you, {name}! Your message has been received. We will get back to you soon.", "success")
        return redirect(url_for("contact"))

    return render_template("contact.html")


if __name__ == "__main__":
    # Local development only — Vercel uses the `app` object directly.
    app.run(debug=os.environ.get("FLASK_DEBUG", "0") == "1")