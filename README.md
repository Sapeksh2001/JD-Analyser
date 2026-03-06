# JD Analyser 🕵️‍♂️💼

An automated **Interview Reverse-Engineering Tool** that takes a Resume PDF and a Job Description PDF, and generates a comprehensive "Deep Audit & High-Leverage Interview Script". It treats the target company as a vendor being audited, providing candidates with a massive strategic advantage.

## 🌟 Features

*   **Dual Document Parsing:** Accurately extracts text from both candidate Resumes and target Job Descriptions (PDFs only).
*   **Multi-Provider AI Intelligence:** Fully configurable backend supporting the industry's best LLM providers (Groq, OpenAI, Gemini, OpenRouter) to bypass rate limits and maximize speed. 
*   **Deep Web Research Automation:** Uses AI-driven live web search to autonomously investigate the company across 5 critical vectors:
    1. Financial & Structural Health
    2. Culture & Sentiment Analysis
    3. Tenure & Headcount Trends
    4. Technology Stack & Engineering Culture
    5. Compensation & Benefits
*   **Strategic Interview Script Generation:** Synthesizes the parsed documents and live research into a clinical, data-driven markdown report.
*   **Premium UI/UX:** A beautiful, responsive, dark-mode web interface with glassmorphism effects and live Server-Sent Events (SSE) streaming progress.
*   **Seamless Export:** Render the script directly in your browser or instantly encode it to a shareable PDF.

## 🛠️ Tech Stack
*   **Backend:** Python 3, Flask, Google Custom Search JSON API, Various AI Provider SDKs (OpenAI, Google GenAI).
*   **Frontend:** Vanilla JS, HTML5, CSS3, Showdown.js (Markdown rendering).
*   **PDF Processing:** PyMuPDF (`fitz`), WeasyPrint.

## 🚀 Installation & Setup

### Prerequisites
* Python 3.9+
* API Keys for your preferred AI Provider (e.g., [Groq](https://console.groq.com/keys) or OpenAI)
* Google Custom Search JSON API Key & Programmable Search Engine ID (for the live research agent)

### 1. Clone the repository
```bash
git clone https://github.com/Sapeksh2001/JD-Analyser.git
cd JD-Analyser
```

### 2. Create a virtual environment
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows use `venv\Scripts\activate`
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure API Keys
1. Copy `config.example.py` to `config.py` (or create a new `config.py` file based on it).
2. Set `AI_PROVIDER` to your preferred engine (e.g., `"groq"`).
3. Paste your specific API key into the corresponding variable (e.g., `GROQ_API_KEY`).
4. (Optional but recommended) Add your Google Custom Search API Key and Engine ID for the live web research functionality inside `agents/researcher.py`. Currently, it gracefully falls back to a mocked state or grounded generation if omitted.

### 5. Run the Application
```bash
python app.py
```
*Navigate to `http://localhost:5000` in your web browser.*

## 💡 How to Use
1. Once the app is running locally, open the interface.
2. Drag and drop your **Resume PDF** into the left zone.
3. Drag and drop the target **Job Description PDF** into the right zone.
4. Click **Start Deep Audit**.
5. Watch the orchestrator execute its extraction, deep research, and analysis phases live.
6. Review the generated script and download it as a PDF!

## 🤝 Contribution
Contributions, issues, and feature requests are welcome! Feel free to check the issues page.

---
*Built to give candidates their leverage back.*
