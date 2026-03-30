"""
app.py  –  Synpulse Resume Formatter  (Flask backend)
Processes uploaded PDF/DOCX resumes and returns branded output in both formats.
"""

import os
import re
import json
import requests
from flask import Flask, request, jsonify, send_file, render_template
from werkzeug.utils import secure_filename
import pdfplumber
from docx import Document as DocxDocument
from pdf_generator  import generate_synpulse_pdf
from docx_generator import generate_synpulse_docx

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024   # 16 MB

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
OUTPUT_FOLDER = os.path.join(os.path.dirname(__file__), 'output')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'pdf', 'docx'}

# ── API credentials (hardcoded for internal use) ──────────────────────────────
OPENROUTER_API_KEY = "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"
OPENROUTER_MODEL   = "nvidia/nemotron-3-nano-30b-a3b:free"


def _allowed(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def _extract_pdf(path: str) -> str:
    text = ''
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text += t + '\n'
    return text


def _extract_docx(path: str) -> str:
    doc  = DocxDocument(path)
    text = ''
    for para in doc.paragraphs:
        if para.text.strip():
            text += para.text + '\n'
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    text += cell.text + ' '
            text += '\n'
    return text


def _call_llm(resume_text: str) -> dict:
    """Send resume text to OpenRouter and get back structured JSON."""
    system_prompt = """You are a professional resume parser. Extract structured information from the provided resume text and return it as a valid JSON object.

Return ONLY a JSON object with this exact structure (no markdown, no explanation, no extra text):
{
  "name": "Full Name",
  "title": "Job Title / Professional Role",
  "about": "Professional summary paragraph",
  "languages": ["Language1", "Language2"],
  "interests": ["Interest1", "Interest2", "Interest3"],
  "expertise": ["Skill 1", "Skill 2", "Skill 3"],
  "avaloq_modules": "Module1, Module2 (only if mentioned, else empty string)",
  "projects": [
    {
      "company": "Company Name",
      "location": "City, Country",
      "role": "Job Title",
      "duration": "Month Year to Month Year",
      "responsibilities": ["Responsibility 1", "Responsibility 2"]
    }
  ],
  "education": [
    {
      "degree": "Degree Name",
      "institution": "Institution Name",
      "duration": "Year to Year",
      "grade": "GPA/Grade if mentioned, else empty string"
    }
  ]
}

Rules:
- Extract ALL work/project experiences from the resume
- Keep responsibilities as concrete bullet-point style sentences
- If avaloq_modules are not in the resume, use empty string ""
- Extract hobbies or interests if mentioned; if not found return empty list []
- Preserve exact dates and durations as written
- Return ONLY valid JSON — no markdown code fences, no preamble, no comments"""

    resp = requests.post(
        'https://openrouter.ai/api/v1/chat/completions',
        headers={
            'Authorization': f'Bearer {OPENROUTER_API_KEY}',
            'Content-Type':  'application/json',
            'HTTP-Referer':  'http://localhost:5000',
            'X-Title':       'Synpulse Resume Formatter',
        },
        json={
            'model':    OPENROUTER_MODEL,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user',   'content': f'Parse this resume and return ONLY a JSON object:\n\n{resume_text}'}
            ],
            'max_tokens':  4000,
            'temperature': 0.1,
        },
        timeout=90,
    )

    if resp.status_code != 200:
        raise Exception(f'OpenRouter API error {resp.status_code}: {resp.text[:300]}')

    content = resp.json()['choices'][0]['message']['content'].strip()

    # Strip markdown fences if model wrapped the JSON
    if content.startswith('```'):
        content = re.sub(r'^```[a-zA-Z]*\n?', '', content)
        content = re.sub(r'\n?```$', '', content).strip()

    # Extract first JSON object if surrounded by text
    m = re.search(r'\{[\s\S]*\}', content)
    if m:
        content = m.group(0)

    return json.loads(content)


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/process-resume', methods=['POST'])
def process_resume():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    if not file or file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not _allowed(file.filename):
        return jsonify({'error': 'Only PDF and DOCX files are allowed'}), 400

    filename  = secure_filename(file.filename)
    filepath  = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    try:
        ext = filename.rsplit('.', 1)[1].lower()
        text = _extract_pdf(filepath) if ext == 'pdf' else _extract_docx(filepath)

        if not text.strip():
            return jsonify({
                'error': 'Could not extract text. Make sure the file is not image-only.'
            }), 400

        # Parse with LLM
        data = _call_llm(text)

        base = filename.rsplit('.', 1)[0]

        # Generate PDF
        pdf_name = f'Synpulse_{base}.pdf'
        pdf_path = os.path.join(OUTPUT_FOLDER, pdf_name)
        generate_synpulse_pdf(data, pdf_path)

        # Generate DOCX
        docx_name = f'Synpulse_{base}.docx'
        docx_path = os.path.join(OUTPUT_FOLDER, docx_name)
        generate_synpulse_docx(data, docx_path)

        return jsonify({
            'success':      True,
            'pdf_url':      f'/api/download/{pdf_name}',
            'docx_url':     f'/api/download/{docx_name}',
            'download_url': f'/api/download/{pdf_name}',   # backward compat
            'resume_data':  data,
        })

    except json.JSONDecodeError as e:
        return jsonify({'error': f'Could not parse the resume structure. Please try again. ({e})'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception:
                pass


@app.route('/api/download/<filename>')
def download_file(filename):
    safe  = secure_filename(filename)
    fpath = os.path.join(OUTPUT_FOLDER, safe)
    if not os.path.exists(fpath):
        return jsonify({'error': 'File not found'}), 404
    mime = ('application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            if safe.endswith('.docx') else 'application/pdf')
    return send_file(fpath, as_attachment=True, download_name=safe, mimetype=mime)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
