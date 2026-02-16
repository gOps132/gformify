# PDF to Google Forms Converter

**Automate the conversion of PDF exams and quizzes into interactive Google Forms.**

This tool extracts questions, options, and answer keys from PDF documents (even those requiring OCR) and programmatically creates a Google Form Quiz, saving hours of manual data entry.

## Why is this useful?

-   **OCR Support**: Extracts text from scanned PDFs and images using Tesseract.
-   **Automated Parsing**: Intelligently identifies questions, multiple-choice options, and logic.
-   **Quiz Mode**: Automatically marks correct answers and adds feedback/explanations for grading.
-   **Bulk Processing**: Handles dozens of questions in seconds.

## Getting Started

### Prerequisites

-   **Python 3.13+**
-   **uv** (for dependency management) or pip
-   **Tesseract OCR** installed on your system (`brew install tesseract` on macOS)
-   **Google Cloud Project** with Forms API and Drive API enabled.

### Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/yourusername/pdf-to-gforms.git
    cd pdf-to-gforms
    ```

2.  **Install dependencies**:
    ```bash
    uv sync
    # Or with pip: pip install -r requirements.txt
    ```

3.  **Setup Google Cloud Credentials**:
    -   Create a project in [Google Cloud Console](https://console.cloud.google.com/).
    -   Enable **Google Forms API** and **Google Drive API**.
    -   Create an **OAuth 2.0 Client ID** (Desktop App).
    -   Download the JSON file and save it as `.secrets/client_secret_....json`.
    -   *Note: You may need to update the `CREDENTIALS_FILE` path in `src/create_form.py` to match your filename.*

## Usage

### 1. Unified Command (Recommended)
Run the full pipeline in one go:

```bash
uv run -m src.api data/input/mock_exam.pdf "My Quiz Title"
```

### 2. Modular Usage (Python API)
You can also use the classes directly in your own scripts:

```python
from src.api import PDFToFormPipeline

pipeline = PDFToFormPipeline(".secrets/client_secret.json")
form_url = pipeline.run("data/input/mock_exam.pdf", "My Quiz")
print(f"Form created: {form_url}")
```

## Project Structure

```
├── src/
│   ├── api.py           # Main entry point and orchestration
│   ├── extraction.py    # PDF extraction logic (PyMuPDF + Tesseract)
│   ├── parsing.py       # Validates and structures text into Quiz objects
│   └── forms.py         # Google Forms API interaction
├── data/
│   ├── input/           # Input PDFs
│   └── output/          # Intermediate files (images, txt, json)
└── .secrets/            # API Credentials (gitignored)
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is open source.
