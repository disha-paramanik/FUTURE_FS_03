"""
app.py
------
Main Flask application for the AI Resume Screening & Candidate Ranking
System (Future Interns - Machine Learning Task 3).

Run with:
    python backend/app.py

Then open:
    http://127.0.0.1:5000
"""

import os
import sys
import uuid
import traceback

from flask import Flask, request, jsonify, render_template

# Allow running this file directly (python backend/app.py) by adding
# the backend directory to sys.path so sibling imports work regardless
# of the current working directory.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from resume_parser import extract_text_from_pdf, get_candidate_name, ResumeParsingError
from nlp_processor import compute_text_similarity
from skill_extractor import extract_skills, compare_skills
from scoring import build_candidate_result, rank_candidates, build_summary

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf"}
MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 20 MB total request size cap

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "frontend", "templates"),
    static_folder=os.path.join(BASE_DIR, "frontend", "static"),
)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/screening")
def screening():
    return render_template("screening.html")


@app.route("/results")
def results():
    return render_template("results.html")


# ---------------------------------------------------------------------------
# API routes
# ---------------------------------------------------------------------------

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "message": "AI Resume Screening API is running."}), 200


@app.route("/api/analyze", methods=["POST"])
def analyze_candidates():
    """
    Main analysis endpoint.

    Expects a multipart/form-data POST with:
        - job_description: str (form field)
        - resumes: one or more PDF files (form field, repeated)

    Returns JSON with ranked candidate results + summary stats.
    """
    try:
        job_description = request.form.get("job_description", "").strip()

        if not job_description:
            return jsonify({
                "error": "Job description is empty. Please paste a job description before analyzing."
            }), 400

        if "resumes" not in request.files:
            return jsonify({
                "error": "No resumes were uploaded. Please upload at least one PDF resume."
            }), 400

        files = request.files.getlist("resumes")
        files = [f for f in files if f and f.filename]

        if not files:
            return jsonify({
                "error": "No resumes were uploaded. Please upload at least one PDF resume."
            }), 400

        jd_skills = extract_skills(job_description)

        candidate_results = []
        warnings = []

        for file in files:
            original_filename = file.filename

            if not allowed_file(original_filename):
                warnings.append(f"'{original_filename}' was skipped (unsupported file type, only PDF is allowed).")
                continue

            # Save with a unique name to avoid collisions; original name kept for display.
            unique_name = f"{uuid.uuid4().hex}.pdf"
            saved_path = os.path.join(UPLOAD_FOLDER, unique_name)

            try:
                file.save(saved_path)

                resume_text = extract_text_from_pdf(saved_path)
                resume_skills = extract_skills(resume_text)

                if not resume_skills:
                    warnings.append(
                        f"'{original_filename}' had no recognized skills detected. "
                        "Its score will rely mainly on text similarity."
                    )

                text_similarity = compute_text_similarity(resume_text, job_description)
                skill_comparison = compare_skills(resume_skills, jd_skills)
                candidate_name = get_candidate_name(resume_text, original_filename)

                result = build_candidate_result(
                    candidate_name=candidate_name,
                    filename=original_filename,
                    text_similarity=text_similarity,
                    skill_comparison=skill_comparison,
                    resume_skills=resume_skills,
                )
                candidate_results.append(result)

            except ResumeParsingError as e:
                warnings.append(f"'{original_filename}' could not be processed: {str(e)}")
            finally:
                # Do not retain uploaded resumes on the server after processing.
                if os.path.exists(saved_path):
                    try:
                        os.remove(saved_path)
                    except OSError:
                        pass

        if not candidate_results:
            return jsonify({
                "error": "None of the uploaded resumes could be processed.",
                "warnings": warnings,
            }), 400

        ranked = rank_candidates(candidate_results)
        summary = build_summary(ranked)

        return jsonify({
            "summary": summary,
            "job_description_skills": jd_skills,
            "candidates": ranked,
            "warnings": warnings,
        }), 200

    except Exception as e:
        # Catch-all safety net so the app never crashes silently.
        traceback.print_exc()
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/api/analyze-resume", methods=["POST"])
def analyze_single_resume():
    """
    Convenience endpoint to analyze exactly one resume against a job
    description. Reuses the same pipeline as /api/analyze.
    """
    try:
        job_description = request.form.get("job_description", "").strip()

        if not job_description:
            return jsonify({"error": "Job description is empty."}), 400

        if "resume" not in request.files or not request.files["resume"].filename:
            return jsonify({"error": "No resume file was uploaded."}), 400

        file = request.files["resume"]

        if not allowed_file(file.filename):
            return jsonify({"error": "Unsupported file type. Please upload a PDF."}), 400

        unique_name = f"{uuid.uuid4().hex}.pdf"
        saved_path = os.path.join(UPLOAD_FOLDER, unique_name)

        try:
            file.save(saved_path)
            resume_text = extract_text_from_pdf(saved_path)
        except ResumeParsingError as e:
            return jsonify({"error": str(e)}), 400
        finally:
            if os.path.exists(saved_path):
                os.remove(saved_path)

        jd_skills = extract_skills(job_description)
        resume_skills = extract_skills(resume_text)
        text_similarity = compute_text_similarity(resume_text, job_description)
        skill_comparison = compare_skills(resume_skills, jd_skills)
        candidate_name = get_candidate_name(resume_text, file.filename)

        result = build_candidate_result(
            candidate_name=candidate_name,
            filename=file.filename,
            text_similarity=text_similarity,
            skill_comparison=skill_comparison,
            resume_skills=resume_skills,
        )
        result["rank"] = 1

        return jsonify({"candidate": result}), 200

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500


@app.errorhandler(413)
def file_too_large(e):
    return jsonify({"error": "Uploaded files are too large. Maximum total size is 20 MB."}), 413


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Resource not found."}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal server error. Please try again."}), 500


if __name__ == "__main__":
    print("=" * 60)
    print(" AI Resume Screening & Candidate Ranking System")
    print(" Future Interns - Machine Learning Task 3")
    print("=" * 60)
    print(" Starting server at http://127.0.0.1:5000")
    print("=" * 60)
    app.run(debug=True, host="127.0.0.1", port=5000)
