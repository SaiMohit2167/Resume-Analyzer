"""
analyzer/feedback_engine.py
Generates rich, contextual resume feedback based on analysis results.
Produces: overall feedback, strengths list, weaknesses list, and keyword suggestions.
"""


def generate_feedback(
    ats_result, resume_score,
    name, email, phone, github_url, linkedin_url,
    skills, education, experience, projects, certifications,
    job_role,
):
    """
    Generate comprehensive feedback for the analyzed resume.

    Returns:
        dict with keys:
          feedback   – list of overall feedback sentences
          strengths  – list of identified strengths
          weaknesses – list of identified weaknesses
    """
    score = ats_result["score"]
    matched = ats_result.get("matched_skills", [])
    missing = ats_result.get("missing_skills", [])
    breakdown = ats_result.get("breakdown", {})

    feedback = []
    strengths = []
    weaknesses = []

    # ── Overall ATS Score Feedback ─────────────────────────────────────────
    if score >= 85:
        feedback.append(
            f"Excellent ATS score of {score}/100! Your resume is highly optimized "
            f"for the {job_role} role."
        )
    elif score >= 70:
        feedback.append(
            f"Good ATS score of {score}/100. A few targeted additions can push you "
            f"into the top-tier range for {job_role} positions."
        )
    elif score >= 50:
        feedback.append(
            f"Moderate ATS score of {score}/100. Your resume has a solid foundation, "
            f"but significant improvements are needed to match {job_role} requirements."
        )
    else:
        feedback.append(
            f"Low ATS score of {score}/100. Your resume needs substantial work to "
            f"be competitive for {job_role} roles."
        )

    # ── Resume Score Feedback ──────────────────────────────────────────────
    if resume_score >= 80:
        feedback.append(
            "Your resume is well-structured and contains all the essential sections."
        )
    elif resume_score >= 60:
        feedback.append(
            "Your resume structure is decent but some important sections could be expanded."
        )
    else:
        feedback.append(
            "Your resume is missing several key sections that recruiters look for."
        )

    # ── Skill Match Feedback ───────────────────────────────────────────────
    if matched:
        feedback.append(
            f"You have {len(matched)} of the required skills: "
            + ", ".join(matched[:5])
            + ("..." if len(matched) > 5 else ".")
        )
        strengths.append(
            f"Strong skill match: {len(matched)} relevant skills identified."
        )

    if missing:
        feedback.append(
            f"You are missing {len(missing)} key skill(s) for this role. "
            "Consider adding them to your resume or upskilling."
        )
        weaknesses.append(
            f"Missing {len(missing)} critical skill(s): "
            + ", ".join(missing[:5])
            + ("..." if len(missing) > 5 else ".")
        )

    # ── Contact Information ────────────────────────────────────────────────
    if email and phone:
        strengths.append("Contact information (email & phone) is present.")
    elif not email:
        weaknesses.append("Email address not detected — ensure it is clearly visible.")
        feedback.append("Add your email address prominently at the top of the resume.")
    elif not phone:
        weaknesses.append("Phone number not detected — add it for recruiter contact.")

    if github_url:
        strengths.append("GitHub profile link found — great for technical roles.")
    else:
        weaknesses.append("No GitHub link detected. Add your profile to showcase your work.")
        feedback.append("Include your GitHub profile link to demonstrate practical coding experience.")

    if linkedin_url:
        strengths.append("LinkedIn profile link found.")
    else:
        feedback.append("Consider adding your LinkedIn profile URL for professional networking visibility.")

    # ── Education Feedback ─────────────────────────────────────────────────
    if education:
        strengths.append(f"Education section is present ({len(education)} entry/entries).")
    else:
        weaknesses.append("Education section is not clearly identified. Make sure it's labeled.")
        feedback.append("Add a clearly labeled 'Education' section with your degree, institution, and year.")

    # ── Experience Feedback ────────────────────────────────────────────────
    if experience:
        strengths.append(f"Work experience section detected ({len(experience)} entry/entries).")
    else:
        weaknesses.append("No work experience or internship detected.")
        feedback.append(
            "Add internship or work experience. Even personal projects count "
            "if listed under an 'Experience' section."
        )

    # ── Projects Feedback ──────────────────────────────────────────────────
    if projects:
        strengths.append(f"Projects section found with {len(projects)} project(s) — excellent!")
    else:
        weaknesses.append("No projects section found.")
        feedback.append(
            "Add a 'Projects' section with 2–4 technical projects. "
            "Include the tech stack and your role."
        )

    # ── Certifications Feedback ────────────────────────────────────────────
    if certifications:
        strengths.append(f"Certifications section present ({len(certifications)} certification(s)).")
    else:
        feedback.append(
            "Consider adding relevant certifications (e.g., AWS, Google, Udemy courses) "
            "to strengthen your resume."
        )

    # ── Keyword Density Feedback ───────────────────────────────────────────
    kw_score = breakdown.get("keyword_density", 0)
    if kw_score >= 15:
        strengths.append("High keyword density — good use of action verbs and technical terms.")
    elif kw_score >= 8:
        feedback.append(
            "Increase keyword density by adding more action verbs like 'developed', "
            "'implemented', 'optimized', 'deployed'."
        )
    else:
        weaknesses.append("Low keyword density — resume lacks action-oriented language.")
        feedback.append(
            "Use strong action verbs at the start of bullet points: Developed, Built, "
            "Designed, Implemented, Deployed, Optimized, Analyzed."
        )

    # ── Missing Skills Suggestions ─────────────────────────────────────────
    if missing:
        feedback.append(
            "Priority skills to add for the " + job_role + " role: "
            + ", ".join(missing[:6])
            + "."
        )

    # ── General Best Practices ─────────────────────────────────────────────
    feedback.append(
        "Keep your resume to 1–2 pages and use clear section headings for ATS readability."
    )
    feedback.append(
        "Quantify achievements wherever possible (e.g., 'Reduced load time by 30%')."
    )
    feedback.append(
        "Tailor your resume for each job application by adjusting keywords to match "
        "the specific job description."
    )

    return {
        "feedback": feedback,
        "strengths": strengths,
        "weaknesses": weaknesses,
    }