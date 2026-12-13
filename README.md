 NammaDoc AI

 Understand Any Document, in Any Language, Anywhere.

NammaDoc AI is an AI-powered web application that helps people understand official documents in simple language. Users can upload a PDF or document photo, select a language, and receive an easy-to-understand explanation.

Problem

Official documents often contain complex language, important deadlines, fees, obligations, and conditions. Many people struggle to understand what these documents mean and what actions they need to take.

 Solution

NammaDoc AI uses AI to explain document content in a simpler and more accessible way.

 Features

- Upload PDF documents (minimum 2 pages).
- Upload document photos (JPG, JPEG, PNG, WEBP).
- Choose from 32 language options.
- Generate plain-language summaries.
- Identify important dates, amounts, obligations, and consequences.
- Generate an interactive next-step checklist.
- Ask questions about the uploaded document.
- Display supporting document quotations and page references for answers.
- Highlight unusual or potentially risky terms.
- Clear the current document from the application.

Technology Stack

- Python
- Flask
- Google Gemini API
- HTML
- CSS
- JavaScript
- pypdf
- Pillow
- python-dotenv

## How to Run Locally

1. Clone this repository:

   `git clone YOUR_GITHUB_REPOSITORY_URL`

2. Open the project folder:

   `cd NammaDoc-AI`

3. Create a virtual environment:

   `python -m venv venv`

4. Activate it on Windows:

   `venv\Scripts\activate`

5. Install dependencies:

   `pip install -r requirements.txt`

6. Create a `.env` file in the project root and add:

   `GEMINI_API_KEY=your_api_key_here`

7. Start the application:

   `python app.py`

8. Open `http://127.0.0.1:5000` in your browser.

AI Integration

Google Gemini is used to:
- Analyze uploaded document content.
- Generate summaries in the selected language.
- Extract important information and create checklists.
- Answer questions using the extracted document text.
- Identify unusual or potentially risky terms.
- Extract text from uploaded document photos.

ChatGPT was used as an AI coding assistant during development. The code was reviewed, edited, and tested as part of the project development process.

 Privacy

- Uploaded files are temporarily processed and deleted from disk after processing.
- Extracted document text is held temporarily in server memory for follow-up questions.
- Users can clear the current document using the Clear Document option.
- The application does not use a persistent document database.

Limitations

- AI-generated explanations may contain errors or omissions.
- Language quality has not been equally tested across all 32 language options.
- Answers depend on the quality of the text extracted from the document.
- Source quotations are checked against the extracted document text.
- Scanned or unclear documents may produce incomplete results.

Important Disclaimer

NammaDoc AI is an informational tool and does not provide legal, financial, or medical advice. Users should consult a qualified professional before making important decisions based on official documents.

Demo reminder:Use fictional or sample documents for testing. Do not upload real personal or confidential documents.

 Hackathon

- Event: Edvinci AI Hackathon 2026
- Track: PS-03 – AI for Local Communities
- Project: NammaDoc AI

Live Demo: Add the deployed application URL here.

Demo Video:Add the demo video link here.
