# AI-Powered Telecom Training Assistant

> **College Project — Problem Statement No. 26**
> Built with **IBM Granite** (via IBM watsonx.ai) · **Python Flask** · **ChromaDB** · **Vercel**

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/YOUR_USERNAME/telecom-training-assistant)

---

## Live Demo

> Deploy to Vercel using the instructions below and your URL will be:
> `https://telecom-training-assistant.vercel.app`

---

## Features

| Feature | Description |
|---|---|
| 📄 **Upload Learning Materials** | Upload telecom PDFs/TXT/DOCX — content is chunked, embedded and indexed in ChromaDB |
| 🔍 **Explain Concepts** | AI-powered plain-language explanations of any telecom topic at beginner/intermediate/advanced level |
| 📝 **Generate Quizzes** | Auto-generate scored multiple-choice quizzes from uploaded docs or any topic |
| 💬 **Interactive Chatbot** | Real-time conversational assistant with RAG-augmented answers and source citations |

---

## Technology Stack

| Layer | Technology |
|---|---|
| AI Model | IBM Granite 3.x (`ibm/granite-3-8b-instruct`) via watsonx.ai |
| Cloud | IBM Cloud (IAM authentication, watsonx.ai service) |
| RAG Pipeline | ChromaDB + sentence-transformers embeddings |
| Backend | Python 3.11 + Flask 3 |
| Frontend | HTML5 + CSS3 + Vanilla JavaScript |
| PDF Processing | PyMuPDF (fitz) |
| Hosting | Vercel (serverless Python functions) |

---

## Project Structure

```
telecom-training-assistant/
├── api/
│   └── index.py              # Vercel serverless entry point
├── backend/
│   ├── app.py                # Flask application factory
│   ├── config.py             # Settings from environment variables
│   ├── requirements.txt      # Python deps (backend)
│   ├── routes/               # Flask Blueprints: upload, chat, quiz, explain
│   ├── services/             # granite_client, rag_engine, vector_store, etc.
│   ├── models/               # Pydantic schemas
│   └── data/                 # uploads/ and vectorstore/ (local dev only)
├── frontend/
│   ├── index.html            # Dashboard
│   ├── upload.html           # Document upload
│   ├── explain.html          # Concept explainer
│   ├── quiz.html             # Quiz generator
│   ├── chat.html             # Chatbot
│   ├── css/                  # main.css, components.css, chat.css
│   └── js/                   # api.js, upload.js, chat.js, quiz.js, explain.js
├── vercel.json               # Vercel routing + build config
├── requirements.txt          # Root-level deps (for Vercel)
├── .env.example              # Credential template
└── README.md
```

---

## Deploying to Vercel

### Step 1 — Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit — Telecom Training Assistant"
# Create a new repo on github.com, then:
git remote add origin https://github.com/YOUR_USERNAME/telecom-training-assistant.git
git push -u origin main
```

### Step 2 — Import into Vercel

1. Go to [vercel.com](https://vercel.com) and sign in (free account works)
2. Click **Add New → Project**
3. Import your GitHub repository
4. Vercel auto-detects the `vercel.json` configuration

### Step 3 — Add Environment Variables

In Vercel project dashboard → **Settings → Environment Variables**, add:

| Variable | Value |
|---|---|
| `WATSONX_API_KEY` | Your IBM Cloud API key |
| `WATSONX_URL` | `https://us-south.ml.cloud.ibm.com` |
| `WATSONX_PROJECT_ID` | Your watsonx.ai project UUID |
| `FLASK_SECRET_KEY` | Any long random string |

### Step 4 — Deploy

Click **Deploy**. Vercel will:
- Install Python dependencies from `requirements.txt`
- Build the serverless function from `api/index.py`
- Serve the `frontend/` static files

Your site will be live at `https://your-project.vercel.app` ✅

---

## Local Development

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/telecom-training-assistant.git
cd telecom-training-assistant

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure credentials
copy .env.example .env
# Edit .env and fill in your IBM Cloud credentials

# 5. Run the development server
python backend/app.py
# Open http://localhost:5000
```

---

## IBM Cloud Credentials

| Variable | Where to find it |
|---|---|
| `WATSONX_API_KEY` | IBM Cloud → Manage → Access (IAM) → API keys → Create |
| `WATSONX_URL` | Based on region: `https://us-south.ml.cloud.ibm.com` |
| `WATSONX_PROJECT_ID` | watsonx.ai → Open project → Manage tab → Project ID |

---

## How the RAG Pipeline Works

```
Student uploads PDF
  → PyMuPDF extracts text page-by-page
  → Text split into 1000-char overlapping chunks
  → Chunks embedded via sentence-transformers
  → Stored in ChromaDB with filename/page metadata

Student asks a question
  → Query embedded
  → Top-5 similar chunks retrieved from ChromaDB
  → Chunks + history assembled into a system prompt
  → IBM Granite 3.x generates a contextual answer
  → Answer + source citations returned to student
```

---

## License

MIT — for educational/college project use.
