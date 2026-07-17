# OCR Web Application

A production-quality Flask web application for extracting text from images using
Tesseract OCR and OpenCV image preprocessing.

---

## Features

- Upload images via a clean web interface
- Automatic image preprocessing (grayscale, denoise, threshold)
- Text extraction via Tesseract OCR
- Display extracted text on a results page
- Modular, extensible architecture (swap OCR engines, add PDF support, etc.)

---

## Tech Stack

| Layer            | Technology                        |
|------------------|-----------------------------------|
| Backend          | Python 3.12+, Flask 3.x           |
| OCR Engine       | Tesseract OCR via `pytesseract`   |
| Image Processing | OpenCV (`opencv-python-headless`) |
| Templating       | Jinja2 (built into Flask)         |
| Frontend         | HTML5, Vanilla CSS, Vanilla JS    |
| WSGI (prod)      | Gunicorn                          |

---

## Project Structure

```
ocr_project/
├── app.py                  # Entry point
├── config.py               # Centralised configuration
├── requirements.txt
├── README.md
├── .gitignore
│
├── app/
│   ├── __init__.py         # Application factory
│   ├── routes.py           # URL route definitions
│   ├── services/
│   │   ├── ocr_service.py       # OCR orchestration
│   │   ├── image_processing.py  # OpenCV preprocessing
│   │   └── file_service.py      # Upload / file management
│   ├── utils/
│   │   ├── validators.py        # Input validation helpers
│   │   └── helpers.py           # General utilities
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   └── result.html
│   └── static/
│       ├── css/style.css
│       ├── js/main.js
│       └── images/
│
├── uploads/                # User-uploaded images (git-ignored)
├── sample_images/          # Demo images for testing
├── tests/
│   └── test_ocr.py
└── instance/               # Local config overrides / SQLite DB
```

---

## Setup

### 1. System dependencies

```bash
# Ubuntu / Debian
sudo apt update && sudo apt install -y tesseract-ocr tesseract-ocr-eng

# macOS (Homebrew)
brew install tesseract
```

### 2. Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Environment variables

```bash
cp .env.example .env
# Edit .env and set SECRET_KEY, TESSERACT_CMD, etc.
```

### 4. Run (development)

```bash
flask --app app run --debug
# or
python app.py
```

### 5. Run (production)

```bash
gunicorn -w 4 -b 0.0.0.0:8000 "app:create_app()"
```

---

## Running Tests

```bash
pytest tests/ -v --tb=short
```

---

## Roadmap

- [ ] PDF support via `pdf2image`
- [ ] Multiple OCR engine support (EasyOCR, PaddleOCR)
- [ ] REST API endpoints
- [ ] User authentication
- [ ] Async OCR processing with Celery + Redis
- [ ] Result persistence with SQLAlchemy

---

## License

MIT
