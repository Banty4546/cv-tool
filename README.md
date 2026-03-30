# Synpulse Resume Formatter

AI-powered resume formatter that converts any PDF/DOCX resume into a Synpulse-branded PDF template.

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set your OpenRouter API key (optional — can also enter in the UI)
```bash
export OPENROUTER_API_KEY="sk-or-v1-your-key-here"
```

Get a free API key at: https://openrouter.ai
The app uses **NVIDIA: Llama 3.1 Nemotron Nano** (free tier) by default.

### 3. Run the server
```bash
python app.py
```

### 4. Open in browser
```
http://localhost:5000
```

## How it works

1. **Upload** — User uploads a PDF or DOCX resume
2. **Extract** — Text is extracted using `pdfplumber` (PDF) or `python-docx` (DOCX)
3. **Parse** — OpenRouter LLM structures the raw text into JSON (name, title, about, expertise, projects, education)
4. **Generate** — `reportlab` renders a Synpulse-branded PDF using the extracted data
5. **Download** — User downloads the formatted PDF

## Project Structure

```
resume_formatter/
├── app.py              # Flask backend & API routes
├── pdf_generator.py    # Synpulse PDF template renderer
├── templates/
│   └── index.html      # Frontend UI
├── uploads/            # Temp upload directory (auto-cleaned)
├── output/             # Generated PDFs
└── requirements.txt
```

## Changing the AI Model

In `app.py`, update `OPENROUTER_MODEL`:
```python
OPENROUTER_MODEL = "nvidia/llama-3.1-nemotron-nano-8b-v1:free"  # free
# or
OPENROUTER_MODEL = "openai/gpt-4o-mini"  # paid, better quality
```

## Customizing the Template

Edit `pdf_generator.py`:
- `SYNPULSE_ORANGE` — brand color
- `draw_synpulse_logo()` — logo appearance
- Section headings, fonts, spacing in `make_styles()`
