# AI Resume Screening & Candidate Ranking System

**Future Interns — Machine Learning Internship, Task 3**

An explainable, NLP-driven system that screens PDF resumes against a job description, extracts and matches skills, computes a transparent match score, ranks candidates, and highlights each candidate's skill gaps — through a clean web dashboard.

> ⚠️ **This is an internship learning project**, built to demonstrate NLP/ML fundamentals (text preprocessing, TF-IDF, cosine similarity, rule-based skill extraction). It is **not** a production-grade hiring-decision system and should not be used to make real employment decisions.

---

## 1. Project Overview

Recruiters and hiring teams often receive far more resumes than they can manually read against a job description. This project automates the *first pass* of that process: it reads each PDF resume, compares it against a pasted job description using both statistical text similarity and rule-based skill matching, and produces a ranked, explainable shortlist.

## 2. Problem Statement

Given:
- A job description (free text)
- One or more candidate resumes (PDF)

Produce:
- A match score (0–100) for each candidate
- A ranked list of candidates by fit
- The specific skills each candidate has that match the role
- The specific skills each candidate is missing relative to the role

...without hardcoding scores, without pure keyword-count gimmicks, and with every number traceable to how it was calculated.

## 3. Objectives

- Build a working end-to-end NLP pipeline for resume screening
- Combine statistical similarity (TF-IDF + cosine similarity) with rule-based skill extraction for a more explainable result than either method alone
- Present results through a clean, professional, responsive web interface
- Keep the codebase simple enough to explain confidently in an internship evaluation

## 4. Features

- 📄 Multi-PDF resume upload (drag & drop or file picker)
- 🧹 Resume text extraction, cleaning, and normalization
- 🧠 NLP preprocessing: tokenization, stopword removal, lemmatization (NLTK)
- 🏷️ Configurable skill dictionary (`data/skills.json`) with 90+ common technical skills across 7 categories
- 🔍 Skill extraction from both resumes and job descriptions
- 📊 TF-IDF vectorization + cosine similarity for text/semantic closeness (scikit-learn)
- 🎯 Transparent, weighted final scoring (skills 60% + text similarity 40%) — fully shown in the UI
- 🏆 Automatic candidate ranking by calculated score
- ⚠️ Skill gap analysis (matched vs. missing skills per candidate)
- 💻 Responsive dashboard: landing page, screening page, results page with candidate detail modal
- 🛡️ Robust error handling for empty inputs, invalid files, and unreadable PDFs
- 🔒 Uploaded resumes are deleted from the server immediately after processing

## 5. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, vanilla JavaScript (no framework) |
| Backend | Python, Flask |
| NLP / ML | NLTK, scikit-learn (TF-IDF, cosine similarity) |
| Data handling | Pandas, NumPy |
| PDF parsing | pdfplumber (primary), PyPDF2 (fallback) |

## 6. System Workflow

```
User pastes Job Description
        │
        ▼
User uploads one or more PDF resumes
        │
        ▼
[Backend] For each resume:
  1. Extract text from PDF        (resume_parser.py)
  2. Clean & normalize text       (nlp_processor.py)
  3. Tokenize + lemmatize         (nlp_processor.py)
  4. Extract skills               (skill_extractor.py)
  5. Extract skills from JD       (skill_extractor.py)
  6. TF-IDF vectorize + cosine similarity  (nlp_processor.py)
  7. Compare skill sets → matched / missing (skill_extractor.py)
  8. Compute weighted final score (scoring.py)
        │
        ▼
Rank all candidates by final score (scoring.py)
        │
        ▼
Return ranked results + summary stats as JSON
        │
        ▼
Frontend renders ranking table + candidate detail view
```

## 7. ML / NLP Methodology

**Text preprocessing pipeline** (`backend/nlp_processor.py`):
1. Lowercase the text
2. Strip URLs, emails, phone numbers, and non-alphanumeric noise (keeping characters used in real skill names like `C++`, `Node.js`)
3. Tokenize with NLTK's `word_tokenize`
4. Remove English stopwords
5. Lemmatize remaining tokens with `WordNetLemmatizer`

**Skill extraction** (`backend/skill_extractor.py`):
- A skill dictionary is loaded from `data/skills.json` (editable without touching code)
- Each skill is matched against the raw resume/JD text using word-boundary-aware, case-insensitive regex — so "Java" doesn't wrongly match inside "JavaScript"
- Skills are matched longest-first so multi-word skills (e.g. "Machine Learning") are captured correctly

**Text similarity** (`backend/nlp_processor.py`):
- The cleaned/lemmatized resume and job description are vectorized with scikit-learn's `TfidfVectorizer`
- Cosine similarity between the two TF-IDF vectors gives a 0–100 text-similarity score, capturing overall topical closeness beyond exact skill keywords

## 8. Scoring Method

```
Final Score = (Text Similarity Score × 0.40) + (Skill Match Percentage × 0.60)
```

- **Skill Match Percentage** = (matched required skills ÷ total required skills in JD) × 100
- **Text Similarity Score** = TF-IDF cosine similarity between resume and JD × 100
- Skills are weighted higher (60%) because concrete required-skill coverage is a stronger, more explainable recruiting signal than general document similarity
- Weights are constants in `backend/scoring.py` (`TEXT_SIMILARITY_WEIGHT`, `SKILL_MATCH_WEIGHT`) — change them in one place to re-tune the system
- Every candidate's detail view shows the exact breakdown: `text_contribution + skill_contribution = final_score`

Recommendation labels:

| Score Range | Label |
|---|---|
| 85–100 | Strong Match |
| 70–84 | Good Match |
| 50–69 | Moderate Match |
| 0–49 | Low Match |

No score is ever randomly generated — every value is derived directly from the text/skill computations above.

## 9. Skill Gap Detection

For each candidate, the system computes:
- **Matched Skills** — skills present in both the resume and the job description
- **Missing Skills** — skills required by the job description but not found in the resume

This is shown in the candidate detail view with green "matched" chips and red "missing" chips, so gaps are visible at a glance, not just implied by the score.

## 10. Project Structure

```
FUTURE_ML_03/
│
├── backend/
│   ├── app.py                # Flask app, routes, request handling
│   ├── resume_parser.py      # PDF text extraction + name detection
│   ├── nlp_processor.py      # Text cleaning, tokenization, TF-IDF similarity
│   ├── scoring.py            # Weighted scoring, ranking, summary stats
│   ├── skill_extractor.py    # Skill dictionary loading + matching
│   └── requirements.txt
│
├── frontend/
│   ├── templates/
│   │   ├── index.html        # Landing / dashboard page
│   │   ├── screening.html    # Job description + resume upload page
│   │   └── results.html      # Ranking table + candidate detail modal
│   └── static/
│       ├── css/style.css
│       └── js/script.js
│
├── data/
│   └── skills.json           # Configurable skill dictionary
│
├── uploads/                   # Temp storage during processing (auto-cleared, gitignored)
├── screenshots/                # Place your evaluation screenshots here
├── README.md
├── .gitignore
└── requirements.txt
```

## 11. Installation (Windows)

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

> First run only: the app auto-downloads the small NLTK corpora it needs (punkt, stopwords, wordnet). This requires an internet connection the first time.

## 12. How to Run

```
python backend\app.py
```

Then open your browser at:

```
http://127.0.0.1:5000
```

You'll land on the overview page → click **Start Screening** → paste a job description → upload one or more PDF resumes → click **Analyze Candidates** → view the ranked results and click any candidate row for the full skill breakdown.

## 13. Example Output

Job description:
```
Python Developer with experience in Python, Flask, SQL, Pandas, NumPy, Machine Learning and Scikit-learn.
```

| Rank | Candidate | Match Score | Recommendation |
|---|---|---|---|
| 1 | Alice Sharma | 81% | Good Match |
| 2 | Carol Mehta | 53% | Moderate Match |
| 3 | Bob Fernandes | 3% | Low Match |

Alice's detail view shows: Skill Match 100%, Text Similarity 52%, Matched Skills: Flask, Machine Learning, NumPy, Pandas, Python, SQL, Scikit-learn — Missing Skills: none.

## 14. Screenshots

Save these into `/screenshots` (referenced in your submission / LinkedIn post):
1. Landing page with the pipeline strip
2. Screening page with a pasted JD and uploaded resumes
3. Results dashboard showing the ranking table
4. Candidate detail modal showing matched/missing skills and score breakdown
5. A terminal screenshot of the app running locally

## 15. Testing

Manual test cases covered during development (see Section 16 for how the reviewer can check for themselves):

| # | Case | Expected Result |
|---|---|---|
| 1 | One resume + one JD | Single ranked result with full breakdown |
| 2 | Multiple resumes + one JD | All candidates ranked by descending final score |
| 3 | Empty job description | `400` error: "Job description is empty..." |
| 4 | Invalid file type (e.g. `.txt`) | File is skipped with a warning; other valid files still processed |
| 5 | Resume with no recognized skills | Warning shown; score still computed from text similarity |
| 6 | Scanned/image-only PDF (no text layer) | Friendly error, app does not crash |
| 7 | No resumes uploaded | `400` error: "No resumes were uploaded..." |

The app has been tested end-to-end against all cases above and does not crash on any of them; invalid inputs return clear JSON error messages instead.

## 16. Limitations

- Skill extraction is dictionary-based, not a trained NER model — skills not in `data/skills.json` won't be detected (the dictionary is easy to extend).
- Candidate name detection is a heuristic based on the top lines of the resume and may occasionally fall back to the filename.
- Scanned/image-only PDFs without a text layer cannot be read (no OCR is included).
- The system is a screening aid, not a hiring decision-maker — final decisions should always involve human judgment.

## 17. Future Improvements

- Add OCR (e.g. Tesseract) for scanned resumes
- Replace dictionary-based skill extraction with a trained spaCy NER model
- Add experience-level and education-level extraction
- Persist results to a database for historical comparisons across roles
- Add authentication for multi-recruiter use
- Export ranked results to CSV/PDF report

## 18. Internship Information

This project was built as **Task 3** of the **Future Interns Machine Learning Internship** program, focused on applying practical NLP/ML techniques (text preprocessing, TF-IDF, cosine similarity, rule-based extraction) to a real-world screening use case.

## 19. Author

Built as part of the Future Interns ML Internship (Task 3: Resume / Candidate Screening System).
