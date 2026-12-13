
from flask import Flask, render_template, request, jsonify
from pypdf import PdfReader
from werkzeug.utils import secure_filename
from google import genai
from google.genai import types
from dotenv import load_dotenv
from PIL import Image
import os
import html
import uuid
import json
import re
import mimetypes

load_dotenv()

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY is missing. Check your .env file.")

client = genai.Client(api_key=api_key)

documents = {}

SUPPORTED_LANGUAGES = {
    "English", "Tamil", "Hindi", "Spanish", "French",
    "German", "Portuguese", "Arabic", "Chinese",
    "Japanese", "Korean", "Russian", "Italian",
    "Dutch", "Telugu", "Malayalam", "Kannada",
    "Bengali", "Marathi", "Gujarati", "Punjabi",
    "Urdu", "Odia", "Turkish", "Thai", "Vietnamese",
    "Indonesian", "Swahili", "Greek", "Hebrew",
    "Polish", "Ukrainian"
}


def parse_json_response(raw):
    raw = (raw or "").strip()
    raw = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        raw,
        flags=re.IGNORECASE
    ).strip()
    return json.loads(raw)


def normalize_text(text):
    return " ".join((text or "").split())


def extract_photo_text(filepath):
    """Extract visible text from an uploaded image using Gemini Vision."""

    with Image.open(filepath) as img:
        img.verify()

    mime_type, _ = mimetypes.guess_type(filepath)

    if mime_type not in ("image/jpeg", "image/png", "image/webp"):
        raise ValueError("Unsupported image format.")

    with open(filepath, "rb") as image_file:
        image_bytes = image_file.read()

    image_part = types.Part.from_bytes(
        data=image_bytes,
        mime_type=mime_type
    )

    prompt = """
Extract all readable text from this document image.

Rules:
- Preserve the original language.
- Preserve dates, amounts, names and numbers accurately.
- Keep headings and paragraphs in reading order.
- Do not summarize or explain.
- Do not invent text that is not visible.
- If any text is unclear, mark it as [unclear].
- Return only the extracted text.
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[prompt, image_part]
    )

    extracted_text = (response.text or "").strip()

    if not extracted_text:
        raise ValueError("No readable text found in this image.")

    return extracted_text


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():

    filepath = None

    if "document" not in request.files:
        return "Please select a document."

    file = request.files["document"]

    if not file.filename:
        return "No file selected."

    original_filename = secure_filename(file.filename)
    extension = os.path.splitext(original_filename)[1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        return "Please upload a PDF, JPG, JPEG, PNG or WEBP file."

    if not original_filename:
        return "Invalid file name."

    filename = str(uuid.uuid4()) + "_" + original_filename
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)

    try:
        file.save(filepath)

        pages = []

        if extension == ".pdf":
            reader = PdfReader(filepath)

            if len(reader.pages) < 2:
                return "Please upload a PDF containing at least 2 pages."

            for page_number, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""

                pages.append({
                    "page": page_number,
                    "text": page_text
                })

        else:
            photo_text = extract_photo_text(filepath)

            pages.append({
                "page": 1,
                "text": photo_text
            })

        document_text = ""

        for page in pages:
            document_text += (
                f"\n\n--- PAGE {page['page']} ---\n"
                + page["text"]
            )

        if not document_text.strip():
            return "No readable text found in this document."

        language = request.form.get(
            "language", "English"
        ).strip()

        if language not in SUPPORTED_LANGUAGES:
            return "Please choose a supported language."

        prompt = f"""
You are NammaDoc AI, a careful multilingual document assistant.

Explain this document entirely in {language}.

Return ONLY one valid JSON object.
Do not add Markdown or text outside the JSON.

Use exactly these keys:

{{
  "analysis": "Complete explanation",
  "checklist": ["Action one", "Action two"]
}}

ANALYSIS MUST INCLUDE:

1. Simple summary.
2. Important dates and deadlines.
3. Amounts and fees.
4. What the reader must do.
5. Consequences explicitly mentioned.
6. Unusual or potentially risky terms, with reasons.

CHECKLIST RULES:
- Include only actions explicitly required or supported by the document.
- Do not invent tasks or general suggestions.
- If there are no actionable instructions, return an empty array.
- Write checklist items in {language}.

ACCURACY RULES:
- Use only information found in the document.
- Do not invent facts, dates, amounts or obligations.
- Preserve dates, amounts and official names accurately.
- If information is missing, say so in {language}.
- Distinguish facts from explanations.
- Do not label a term illegal without sufficient evidence.
- Do not provide legal, financial or medical advice.
- Mention uncertainty if the document text is unclear.

DOCUMENT:
{document_text[:20000]}
"""

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        data = parse_json_response(response.text)

        analysis = data.get("analysis", "")
        checklist = data.get("checklist", [])

        if not isinstance(analysis, str):
            raise ValueError("Invalid analysis format.")

        if not isinstance(checklist, list):
            raise ValueError("Invalid checklist format.")

        checklist = [
            item.strip()
            for item in checklist
            if isinstance(item, str) and item.strip()
        ]

        document_id = str(uuid.uuid4())

        documents[document_id] = {
            "pages": pages,
            "language": language
        }

        checklist_html = ""

        for item in checklist:
            safe_item = html.escape(item)

            checklist_html += f"""
                <label class="check-item">
                    <input type="checkbox" class="task-checkbox">
                    <span>{safe_item}</span>
                </label>
            """

        if not checklist:
            checklist_html = """
                <p>No actionable checklist items were identified
                in this document.</p>
            """

        safe_analysis = html.escape(analysis)
        safe_language = html.escape(language)
        safe_document_id = html.escape(document_id)

        return f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>NammaDoc AI Analysis</title>

            <style>
                body {{
                    font-family: Arial, sans-serif;
                    background: #f4f7fc;
                    color: #1e293b;
                    padding: 20px;
                    line-height: 1.7;
                }}

                .result {{
                    max-width: 950px;
                    margin: 25px auto;
                    background: white;
                    padding: 30px;
                    border-radius: 15px;
                    box-shadow: 0 4px 15px rgba(0,0,0,0.06);
                }}

                .analysis {{
                    white-space: pre-wrap;
                    overflow-wrap: anywhere;
                    font-size: 15px;
                    line-height: 1.9;
                }}

                .checklist, .qa {{
                    margin-top: 30px;
                    padding: 22px;
                    background: #f8fafc;
                    border-radius: 12px;
                }}

                .check-item {{
                    display: flex;
                    align-items: flex-start;
                    gap: 12px;
                    padding: 12px 0;
                    border-bottom: 1px solid #e2e8f0;
                    cursor: pointer;
                }}

                .check-item input {{
                    margin-top: 6px;
                    width: 18px;
                    height: 18px;
                    flex-shrink: 0;
                }}

                .check-item.completed span {{
                    text-decoration: line-through;
                    color: #64748b;
                }}

                .progress {{
                    color: #2563eb;
                    font-weight: bold;
                }}

                input[type="text"] {{
                    box-sizing: border-box;
                    width: 100%;
                    padding: 12px;
                    border: 1px solid #cbd5e1;
                    border-radius: 8px;
                    margin-bottom: 12px;
                }}

                button {{
                    padding: 11px 18px;
                    background: #2563eb;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    cursor: pointer;
                    margin: 5px 5px 5px 0;
                }}

                button:disabled {{
                    opacity: 0.6;
                    cursor: not-allowed;
                }}

                .answer {{
                    background: white;
                    padding: 15px;
                    border-radius: 8px;
                    margin-top: 15px;
                    white-space: pre-wrap;
                    overflow-wrap: anywhere;
                }}

                .disclaimer {{
                    background: #fff7ed;
                    padding: 15px;
                    border-radius: 8px;
                    margin-top: 25px;
                    font-size: 14px;
                }}

                a {{
                    display: inline-block;
                    margin-top: 22px;
                    color: #2563eb;
                    font-weight: bold;
                }}
            </style>
        </head>

        <body>
            <main class="result">

                <h1>NammaDoc AI Analysis</h1>

                <p>Explanation language: {safe_language}</p>

                <section class="analysis">{safe_analysis}</section>

                <section class="checklist">
                    <h2>Next-Step Checklist</h2>

                    <p class="progress" id="progress">
                        0 / {len(checklist)} completed
                    </p>

                    {checklist_html}
                </section>

                <section class="qa">
                    <h2>Ask Your Document</h2>

                    <p>
                        Ask questions about your uploaded document.
                        Answers are based only on its extracted text.
                    </p>

                    <input
                        type="text"
                        id="question"
                        maxlength="1000"
                        placeholder="Type your question here..."
                    >

                    <button id="askButton" onclick="askQuestion()">
                        Ask NammaDoc AI
                    </button>

                    <div id="answer" class="answer" style="display:none;"></div>

                    <button onclick="clearDocument()">Clear Document</button>
                </section>

                <div class="disclaimer">
                    AI-generated explanations may contain errors.
                    This is not legal, financial or medical advice.
                    Consult a qualified professional when needed.
                </div>

                <a href="/">Analyze another document</a>
            </main>

            <script>
                const documentId = "{safe_document_id}";

                const checkboxes = document.querySelectorAll(".task-checkbox");

                function updateProgress() {{
                    let completed = 0;

                    checkboxes.forEach(function(box) {{
                        const label = box.closest(".check-item");

                        if (box.checked) {{
                            completed++;
                            label.classList.add("completed");
                        }} else {{
                            label.classList.remove("completed");
                        }}
                    }});

                    document.getElementById("progress").textContent =
                        completed + " / " + checkboxes.length + " completed";
                }}

                checkboxes.forEach(function(box) {{
                    box.addEventListener("change", updateProgress);
                }});

                updateProgress();

                async function askQuestion() {{
                    const question = document.getElementById("question").value.trim();
                    const answerBox = document.getElementById("answer");
                    const button = document.getElementById("askButton");

                    if (!question) {{
                        alert("Please enter a question.");
                        return;
                    }}

                    button.disabled = true;
                    button.textContent = "Thinking...";
                    answerBox.style.display = "block";
                    answerBox.textContent = "Analyzing your question...";

                    try {{
                        const response = await fetch("/ask", {{
                            method: "POST",
                            headers: {{
                                "Content-Type": "application/json"
                            }},
                            body: JSON.stringify({{
                                document_id: documentId,
                                question: question
                            }})
                        }});

                        const result = await response.json();

                        if (!response.ok) {{
                            throw new Error(result.error || "Unable to answer.");
                        }}

                        let output = "Answer: " + result.answer;

                        if (result.quote) {{
                            output += "\\n\\nSource quotation: " + result.quote;
                        }}

                        if (result.page) {{
                            output += "\\nPage: " + result.page;
                        }}

                        if (result.not_found) {{
                            output += "\\n\\nNo supporting quotation is available because this information is not mentioned in the document.";
                        }}

                        if (result.citation_warning) {{
                            output += "\\n\\n" + result.citation_warning;
                        }}

                        answerBox.textContent = output;

                    }} catch (error) {{
                        answerBox.textContent = error.message;
                    }}

                    button.disabled = false;
                    button.textContent = "Ask NammaDoc AI";
                }}

                async function clearDocument() {{
                    try {{
                        const response = await fetch("/clear", {{
                            method: "POST",
                            headers: {{
                                "Content-Type": "application/json"
                            }},
                            body: JSON.stringify({{
                                document_id: documentId
                            }})
                        }});

                        if (response.ok) {{
                            alert("Document data cleared.");
                            window.location.href = "/";
                        }} else {{
                            alert("Unable to clear document data.");
                        }}
                    }} catch (error) {{
                        alert("Unable to clear document data.");
                    }}
                }}
            </script>
        </body>
        </html>
        """

    except Exception as e:
        print("Upload Error:", e)
        return "Unable to analyze this document. Please try again."

    finally:
        if filepath and os.path.exists(filepath):
            os.remove(filepath)


@app.route("/ask", methods=["POST"])
def ask():

    data = request.get_json(silent=True) or {}

    document_id = data.get("document_id", "")
    question = data.get("question", "").strip()

    if not document_id or document_id not in documents:
        return jsonify({
            "error": "Document data not found. Please upload again."
        }), 404

    if not question:
        return jsonify({
            "error": "Please enter a question."
        }), 400

    if len(question) > 1000:
        return jsonify({
            "error": "Question is too long."
        }), 400

    document = documents[document_id]
    pages = document["pages"]
    language = document["language"]

    page_content = ""

    for page in pages:
        page_content += (
            f"\n\nPAGE {page['page']}:\n{page['text']}"
        )

    prompt = f"""
You are NammaDoc AI, a document-grounded question answering assistant.

Answer the user's question using ONLY the document below.

USER QUESTION:
{question}

ANSWER LANGUAGE:
{language}

Return ONLY valid JSON with exactly these keys:

{{
  "answer": "Answer in {language}",
  "quote": "An exact supporting sentence from the document",
  "page": 1,
  "not_found": false
}}

STRICT RULES:

1. Use only the supplied document.
2. Never use outside knowledge.
3. If the answer is available, give a concise answer.
4. Copy one complete exact supporting sentence from the document.
5. Preserve the original wording and punctuation in the quote.
6. Return the correct page number.
7. Never invent a quotation.
8. If the answer is not available, use:
   answer: "The document doesn't say."
   quote: ""
   page: null
   not_found: true
9. If the answer is not available, do not guess.
10. Write the answer in {language}.
11. The source quote must remain in the document's original language.
12. Do not provide legal, financial or medical advice.

DOCUMENT:
{page_content[:20000]}
"""

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        result = parse_json_response(response.text)

        answer = result.get("answer", "")
        quote = result.get("quote", "")
        page_number = result.get("page")
        not_found = result.get("not_found", False)

        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Invalid answer.")

        if not isinstance(quote, str):
            quote = ""

        if not_found is True or (
            not quote and page_number is None
        ):
            return jsonify({
                "answer": answer,
                "quote": "",
                "page": None,
                "not_found": True
            })

        try:
            if page_number is not None:
                page_number = int(page_number)
        except (ValueError, TypeError):
            page_number = None

        verified_page = None

        if quote and page_number is not None:
            for page in pages:
                if page["page"] == page_number:

                    normalized_quote = normalize_text(quote)
                    normalized_text = normalize_text(page["text"])

                    if normalized_quote in normalized_text:
                        verified_page = page_number

                    break

        if verified_page is None:
            return jsonify({
                "answer": answer,
                "quote": "",
                "page": None,
                "not_found": False,
                "citation_warning": "Supporting quotation could not be verified. Please check the original document."
            })

        return jsonify({
            "answer": answer,
            "quote": quote,
            "page": verified_page,
            "not_found": False
        })

    except Exception as e:
        print("Q&A Error:", e)

        return jsonify({
            "error": "Unable to answer this question. Please try again."
        }), 500


@app.route("/clear", methods=["POST"])
def clear_document():

    data = request.get_json(silent=True) or {}
    document_id = data.get("document_id", "")

    if document_id:
        documents.pop(document_id, None)

    return jsonify({
        "message": "Document data cleared."
    })


@app.errorhandler(413)
def file_too_large(error):
    return "File is too large. Maximum upload size is 10 MB.", 413


if __name__ == "__main__":
    app.run(debug=True)
