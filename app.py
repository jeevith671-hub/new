from flask import Flask, render_template, request, jsonify
from PyPDF2 import PdfReader
from docx import Document
from werkzeug.utils import secure_filename
import os
import re

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "docx"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# =========================================================
# INTERVIEW QUESTIONS
# =========================================================

INTERVIEW_DATA = {

    "Data Analyst": [
        {
            "question": "What is data analysis?",
            "keywords": [
                "data",
                "analyze",
                "analysis",
                "information",
                "insights"
            ]
        },
        {
            "question": "What is Python used for in data analysis?",
            "keywords": [
                "python",
                "data",
                "analysis",
                "pandas",
                "numpy"
            ]
        },
        {
            "question": "What is a CSV file?",
            "keywords": [
                "csv",
                "comma",
                "separated",
                "values",
                "data"
            ]
        },
        {
            "question": "What is data visualization?",
            "keywords": [
                "data",
                "visualization",
                "chart",
                "graph",
                "visual"
            ]
        },
        {
            "question": "What is the difference between mean and median?",
            "keywords": [
                "mean",
                "average",
                "median",
                "middle",
                "value"
            ]
        }
    ],

    "Data Scientist": [
        {
            "question": "What is data science?",
            "keywords": [
                "data",
                "science",
                "statistics",
                "machine",
                "learning"
            ]
        },
        {
            "question": "What is machine learning?",
            "keywords": [
                "machine",
                "learning",
                "data",
                "model",
                "patterns"
            ]
        },
        {
            "question": "What is supervised learning?",
            "keywords": [
                "supervised",
                "learning",
                "labelled",
                "data",
                "training"
            ]
        },
        {
            "question": "What is a dataset?",
            "keywords": [
                "dataset",
                "data",
                "collection",
                "rows",
                "columns"
            ]
        },
        {
            "question": "What is overfitting?",
            "keywords": [
                "overfitting",
                "model",
                "training",
                "data",
                "generalize"
            ]
        }
    ],

    "Software Developer": [
        {
            "question": "What is software development?",
            "keywords": [
                "software",
                "development",
                "application",
                "program",
                "build"
            ]
        },
        {
            "question": "What is Python?",
            "keywords": [
                "python",
                "programming",
                "language",
                "code",
                "software"
            ]
        },
        {
            "question": "What is an algorithm?",
            "keywords": [
                "algorithm",
                "steps",
                "problem",
                "solution",
                "procedure"
            ]
        },
        {
            "question": "What is debugging?",
            "keywords": [
                "debugging",
                "bugs",
                "errors",
                "code",
                "fix"
            ]
        },
        {
            "question": "What is a database?",
            "keywords": [
                "database",
                "data",
                "store",
                "information",
                "records"
            ]
        }
    ]
}


# =========================================================
# HOME PAGE
# =========================================================

@app.route("/")
def home():
    return render_template("index.html")


# =========================================================
# GET QUESTIONS
# =========================================================

@app.route("/questions")
def get_questions():

    role = request.args.get("role", "Data Analyst")

    if role not in INTERVIEW_DATA:
        role = "Data Analyst"

    questions = [
        item["question"]
        for item in INTERVIEW_DATA[role]
    ]

    return jsonify({
        "role": role,
        "questions": questions
    })


# =========================================================
# ANSWER SCORING
# =========================================================

@app.route("/analyze", methods=["POST"])
def analyze_answer():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "score": 0,
            "message": "Invalid answer."
        }), 400

    role = data.get("role", "Data Analyst")
    question_index = data.get("question_index", 0)
    answer = data.get("answer", "").strip().lower()

    if role not in INTERVIEW_DATA:
        return jsonify({
            "score": 0,
            "message": "Invalid course."
        }), 400

    try:
        question_index = int(question_index)
    except (ValueError, TypeError):
        return jsonify({
            "score": 0,
            "message": "Invalid question."
        }), 400

    if question_index < 0 or question_index >= len(INTERVIEW_DATA[role]):
        return jsonify({
            "score": 0,
            "message": "Invalid question."
        }), 400

    if not answer:
        return jsonify({
            "score": 0,
            "message": "No answer provided — 0/2 marks."
        })

    question_data = INTERVIEW_DATA[role][question_index]
    keywords = question_data["keywords"]

    # Clean answer
    words = re.findall(r"[a-zA-Z]+", answer)

    if len(words) < 3:
        return jsonify({
            "score": 0,
            "message": "Answer is too short — 0/2 marks."
        })

    # Count matching concepts
    matched_keywords = []

    for keyword in keywords:

        keyword_lower = keyword.lower()

        if keyword_lower in answer:
            matched_keywords.append(keyword)

    match_count = len(set(matched_keywords))

    total_keywords = len(keywords)

    percentage = (match_count / total_keywords) * 100

    # Correct = 2
    # Partially correct = 1
    # Wrong = 0

    if percentage >= 60:
        score = 2
        message = "Excellent! Correct answer — 2/2 marks."

    elif percentage >= 25:
        score = 1
        message = "Partially correct answer — 1/2 marks."

    else:
        score = 0
        message = "Wrong answer — 0/2 marks."

    return jsonify({
        "score": score,
        "message": message,
        "matched": matched_keywords
    })


# =========================================================
# RESUME FUNCTIONS
# =========================================================

def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def extract_pdf_text(filepath):

    text = ""

    reader = PdfReader(filepath)

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text += page_text + "\n"

    return text


def extract_docx_text(filepath):

    text = ""

    document = Document(filepath)

    for paragraph in document.paragraphs:

        if paragraph.text.strip():
            text += paragraph.text + "\n"

    return text


# =========================================================
# RESUME ANALYZER
# =========================================================

@app.route("/resume", methods=["POST"])
def analyze_resume():

    if "resume" not in request.files:

        return jsonify({
            "error": "Please select a resume."
        }), 400

    file = request.files["resume"]

    if file.filename == "":

        return jsonify({
            "error": "Please select a resume."
        }), 400

    if not allowed_file(file.filename):

        return jsonify({
            "error": "Only PDF and DOCX files are supported."
        }), 400

    filename = secure_filename(file.filename)

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    try:

        file.save(filepath)

        extension = filename.rsplit(".", 1)[1].lower()

        if extension == "pdf":

            text = extract_pdf_text(filepath)

        else:

            text = extract_docx_text(filepath)

        text_lower = text.lower()

        if not text.strip():

            return jsonify({
                "error": "Could not extract text from this resume."
            }), 400

        # Resume sections
        sections = {
            "Contact Information": [
                "email",
                "phone",
                "linkedin"
            ],

            "Education": [
                "education",
                "degree",
                "university",
                "college"
            ],

            "Skills": [
                "skills",
                "technical skills"
            ],

            "Projects": [
                "projects",
                "project"
            ],

            "Experience": [
                "experience",
                "internship",
                "work experience"
            ]
        }

        section_score = 0
        found_sections = []

        for section, keywords in sections.items():

            found = False

            for keyword in keywords:

                if keyword in text_lower:

                    found = True
                    break

            if found:

                section_score += 1
                found_sections.append(section)

        # Technical skills
        skills = [
            "python",
            "java",
            "c++",
            "sql",
            "excel",
            "power bi",
            "tableau",
            "pandas",
            "numpy",
            "machine learning",
            "data analysis",
            "html",
            "css",
            "javascript",
            "flask",
            "git"
        ]

        found_skills = []

        for skill in skills:

            if skill in text_lower:
                found_skills.append(skill)

        # Projects
        project_keywords = [
            "project",
            "developed",
            "built",
            "created",
            "implemented"
        ]

        project_count = sum(
            text_lower.count(word)
            for word in project_keywords
        )

        # Word count
        word_count = len(text.split())

        # Calculate score
        section_points = (section_score / 5) * 40

        skill_points = min(
            (len(found_skills) / 8) * 30,
            30
        )

        project_points = min(
            (project_count / 5) * 20,
            20
        )

        length_points = 10 if word_count >= 150 else 5

        final_score = round(
            section_points
            + skill_points
            + project_points
            + length_points
        )

        final_score = min(final_score, 100)

        if final_score >= 80:

            message = "Excellent resume. It has strong overall coverage."

        elif final_score >= 60:

            message = "Good resume. A few areas can be improved."

        elif final_score >= 40:

            message = "Average resume. Consider adding more skills and projects."

        else:

            message = "Resume needs improvement. Add more relevant information."

        return jsonify({

            "score": final_score,

            "message": message,

            "word_count": word_count,

            "skills": found_skills,

            "sections": found_sections

        })

    except Exception as error:

        return jsonify({
            "error": "Could not analyze the resume: " + str(error)
        }), 500

    finally:

        if os.path.exists(filepath):

            try:
                os.remove(filepath)

            except OSError:
                pass


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )