"""
database/db.py
Complete SQLite database layer for Smart Resume Analyzer.
Handles all CRUD operations for resume analyses.
"""
import json
import os
import sqlite3
from datetime import datetime

# Path setup
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# On Vercel the filesystem is read-only except for /tmp, so use /tmp there.
# Local development keeps the DB alongside the project for easy inspection.
if os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"):
    DATABASE_PATH = "/tmp/resume_analyzer.db"
else:
    DATABASE_PATH = os.environ.get(
        "RESUME_DB_PATH",
        os.path.join(BASE_DIR, "database", "resume_analyzer.db"),
    )

# ─── Schema ───────────────────────────────────────────────────────────────────

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS resume_analyses (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_name TEXT,
    email          TEXT,
    phone          TEXT,
    github_url     TEXT,
    linkedin_url   TEXT,
    job_role       TEXT,
    filename       TEXT,
    skills         TEXT,
    education      TEXT,
    experience     TEXT,
    projects       TEXT,
    certifications TEXT,
    languages      TEXT,
    matched_skills TEXT,
    missing_skills TEXT,
    ats_score      INTEGER,
    resume_score   INTEGER,
    ats_breakdown  TEXT,
    feedback       TEXT,
    strengths      TEXT,
    weaknesses     TEXT,
    uploaded_at    TEXT NOT NULL
);
"""


# ─── Connection ───────────────────────────────────────────────────────────────

def get_connection():
    """Return a SQLite connection with Row factory enabled."""
    db_dir = os.path.dirname(DATABASE_PATH)
    if db_dir:  # Avoid calling makedirs with empty string
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they do not exist."""
    with get_connection() as conn:
        conn.execute(CREATE_TABLE_SQL)
        conn.commit()


# ─── Serialization helpers ────────────────────────────────────────────────────

def _encode(value):
    """Encode a Python list/dict to JSON string for storage."""
    return json.dumps(value or [])


def _decode_list(value):
    """Decode a JSON string back to a Python list."""
    if not value:
        return []
    try:
        result = json.loads(value)
        return result if isinstance(result, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def _decode_dict(value):
    """Decode a JSON string back to a Python dict."""
    if not value:
        return {}
    try:
        result = json.loads(value)
        return result if isinstance(result, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def _row_to_dict(row):
    """Convert a sqlite3.Row to a plain Python dict."""
    if row is None:
        return None
    return {
        "id":             row["id"],
        "candidate_name": row["candidate_name"] or "",
        "email":          row["email"] or "",
        "phone":          row["phone"] or "",
        "github_url":     row["github_url"] or "",
        "linkedin_url":   row["linkedin_url"] or "",
        "job_role":       row["job_role"] or "",
        "filename":       row["filename"] or "",
        "skills":         _decode_list(row["skills"]),
        "education":      _decode_list(row["education"]),
        "experience":     _decode_list(row["experience"]),
        "projects":       _decode_list(row["projects"]),
        "certifications": _decode_list(row["certifications"]),
        "languages":      _decode_list(row["languages"]),
        "matched_skills": _decode_list(row["matched_skills"]),
        "missing_skills": _decode_list(row["missing_skills"]),
        "ats_score":      row["ats_score"] or 0,
        "resume_score":   row["resume_score"] or 0,
        "ats_breakdown":  _decode_dict(row["ats_breakdown"]),
        "feedback":       _decode_list(row["feedback"]),
        "strengths":      _decode_list(row["strengths"]),
        "weaknesses":     _decode_list(row["weaknesses"]),
        "uploaded_at":    row["uploaded_at"],
    }


# ─── CRUD operations ──────────────────────────────────────────────────────────

def save_analysis(
    candidate_name, email, phone, github_url, linkedin_url,
    job_role, filename, skills, education, experience,
    projects, certifications, languages,
    matched_skills, missing_skills,
    ats_score, resume_score, ats_breakdown,
    feedback, strengths, weaknesses,
    uploaded_at=None,
    record_id=None,
):
    """Insert or restore an analysis record and return its row id."""
    if not uploaded_at:
        uploaded_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection() as conn:
        if record_id:
            cursor = conn.execute(
                """
                INSERT OR REPLACE INTO resume_analyses (
                    id, candidate_name, email, phone, github_url, linkedin_url,
                    job_role, filename, skills, education, experience,
                    projects, certifications, languages,
                    matched_skills, missing_skills,
                    ats_score, resume_score, ats_breakdown,
                    feedback, strengths, weaknesses, uploaded_at
                ) VALUES (
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?
                )
                """,
                (
                    int(record_id),
                    candidate_name or "",
                    email or "",
                    phone or "",
                    github_url or "",
                    linkedin_url or "",
                    job_role or "",
                    filename or "",
                    _encode(skills),
                    _encode(education),
                    _encode(experience),
                    _encode(projects),
                    _encode(certifications),
                    _encode(languages),
                    _encode(matched_skills),
                    _encode(missing_skills),
                    int(ats_score or 0),
                    int(resume_score or 0),
                    json.dumps(ats_breakdown or {}),
                    _encode(feedback),
                    _encode(strengths),
                    _encode(weaknesses),
                    uploaded_at,
                ),
            )
            conn.commit()
            return int(record_id)
        else:
            cursor = conn.execute(
                """
                INSERT INTO resume_analyses (
                    candidate_name, email, phone, github_url, linkedin_url,
                    job_role, filename, skills, education, experience,
                    projects, certifications, languages,
                    matched_skills, missing_skills,
                    ats_score, resume_score, ats_breakdown,
                    feedback, strengths, weaknesses, uploaded_at
                ) VALUES (
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?
                )
                """,
                (
                    candidate_name or "",
                    email or "",
                    phone or "",
                    github_url or "",
                    linkedin_url or "",
                    job_role or "",
                    filename or "",
                    _encode(skills),
                    _encode(education),
                    _encode(experience),
                    _encode(projects),
                    _encode(certifications),
                    _encode(languages),
                    _encode(matched_skills),
                    _encode(missing_skills),
                    int(ats_score or 0),
                    int(resume_score or 0),
                    json.dumps(ats_breakdown or {}),
                    _encode(feedback),
                    _encode(strengths),
                    _encode(weaknesses),
                    uploaded_at,
                ),
            )
            conn.commit()
            return cursor.lastrowid


def sync_analyses(analyses_list):
    """
    Sync a list of analysis records (e.g. from client localStorage).
    Inserts any records not already present in the database.
    Returns list of all synced record IDs.
    """
    if not isinstance(analyses_list, list):
        return []

    with get_connection() as conn:
        existing_ids = {
            row[0] for row in conn.execute("SELECT id FROM resume_analyses").fetchall()
        }

    synced_ids = []
    for item in analyses_list:
        if not isinstance(item, dict):
            continue
        item_id = item.get("id")
        if item_id and item_id in existing_ids:
            synced_ids.append(item_id)
            continue

        try:
            saved_id = save_analysis(
                candidate_name=item.get("candidate_name", ""),
                email=item.get("email", ""),
                phone=item.get("phone", ""),
                github_url=item.get("github_url", ""),
                linkedin_url=item.get("linkedin_url", ""),
                job_role=item.get("job_role", ""),
                filename=item.get("filename", ""),
                skills=item.get("skills", []),
                education=item.get("education", []),
                experience=item.get("experience", []),
                projects=item.get("projects", []),
                certifications=item.get("certifications", []),
                languages=item.get("languages", []),
                matched_skills=item.get("matched_skills", []),
                missing_skills=item.get("missing_skills", []),
                ats_score=item.get("ats_score", 0),
                resume_score=item.get("resume_score", 0),
                ats_breakdown=item.get("ats_breakdown", {}),
                feedback=item.get("feedback", []),
                strengths=item.get("strengths", []),
                weaknesses=item.get("weaknesses", []),
                uploaded_at=item.get("uploaded_at"),
                record_id=item_id,
            )
            synced_ids.append(saved_id)
        except Exception as e:
            print(f"[Sync Warning] Could not restore record {item_id}: {e}")

    return synced_ids


def get_analysis(analysis_id):
    """Fetch a single analysis by id."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM resume_analyses WHERE id = ?",
            (analysis_id,),
        ).fetchone()
    return _row_to_dict(row)


def get_latest_analysis():
    """Fetch the most recently saved analysis."""
    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM resume_analyses ORDER BY id DESC LIMIT 1"
            ).fetchone()
        return _row_to_dict(row)
    except Exception:
        return None


def get_recent_analyses(limit=5):
    """Fetch the N most recent analyses (summary fields only)."""
    try:
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM resume_analyses ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [_row_to_dict(row) for row in rows]
    except Exception:
        return []


def get_all_analyses():
    """Fetch every analysis record, newest first."""
    try:
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM resume_analyses ORDER BY id DESC"
            ).fetchall()
        return [_row_to_dict(row) for row in rows]
    except Exception:
        return []


def delete_analysis(analysis_id):
    """Delete an analysis record by id. Returns True if deleted."""
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM resume_analyses WHERE id = ?",
            (analysis_id,),
        )
        conn.commit()
    return cursor.rowcount > 0


def clear_all_analyses():
    """Delete all analysis records from the database."""
    with get_connection() as conn:
        conn.execute("DELETE FROM resume_analyses")
        conn.commit()
    return True


def get_stats():
    """Return aggregate statistics across all analyses."""
    default = {"total": 0, "avg_ats": 0, "avg_resume": 0, "best_ats": 0}
    try:
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    ROUND(AVG(ats_score), 1) AS avg_ats,
                    ROUND(AVG(resume_score), 1) AS avg_resume,
                    MAX(ats_score) AS best_ats
                FROM resume_analyses
                """
            ).fetchone()
        if row:
            return {
                "total": row["total"] or 0,
                "avg_ats": row["avg_ats"] or 0,
                "avg_resume": row["avg_resume"] or 0,
                "best_ats": row["best_ats"] or 0,
            }
    except Exception:
        pass
    return default
