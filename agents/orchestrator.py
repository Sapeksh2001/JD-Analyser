"""
Orchestrator Agent — Controls the multi-phase agentic pipeline.
Coordinates PDF parsing, research, analysis, and report generation.
"""
import uuid
import threading
import time
import json
from agents.pdf_parser import extract_text_from_pdf_bytes, identify_company_and_role
from agents.researcher import ResearchAgent
from agents.report_generator import ReportGenerator

# In-memory job store
jobs = {}


class JobStatus:
    PENDING = "pending"
    EXTRACTING = "extracting"
    RESEARCHING = "researching"
    ANALYZING = "analyzing"
    GENERATING = "generating"
    COMPLETE = "complete"
    ERROR = "error"


class Job:
    def __init__(self, job_id):
        self.id = job_id
        self.status = JobStatus.PENDING
        self.progress = 0
        self.current_step = ""
        self.events = []
        self.report_md = ""
        self.report_html = ""
        self.error = None
        self.parsed_data = None
        self.research_results = None

    def emit_event(self, event_type, message, progress=None):
        """Add a progress event."""
        if progress is not None:
            self.progress = progress
        self.current_step = message
        self.events.append({
            "type": event_type,
            "message": message,
            "progress": self.progress,
            "timestamp": time.time()
        })

    def to_dict(self):
        return {
            "id": self.id,
            "status": self.status,
            "progress": self.progress,
            "current_step": self.current_step,
            "events": self.events[-10:],  # Last 10 events
            "has_report": bool(self.report_md),
            "error": self.error
        }


def create_job():
    """Create a new analysis job."""
    job_id = str(uuid.uuid4())[:8]
    job = Job(job_id)
    jobs[job_id] = job
    return job


def get_job(job_id):
    """Get a job by ID."""
    return jobs.get(job_id)


def run_pipeline(job_id, resume_bytes, jd_bytes):
    """
    Run the full analysis pipeline in a background thread.
    
    Pipeline stages:
    1. EXTRACT: Parse PDFs → structured text
    2. RESEARCH: Web search for company intelligence
    3. ANALYZE: AI-powered data synthesis
    4. GENERATE: Create the interview audit report
    """
    job = get_job(job_id)
    if not job:
        return

    try:
        # ══════════════════════════════════════════
        # STAGE 1: EXTRACTION
        # ══════════════════════════════════════════
        job.status = JobStatus.EXTRACTING
        job.emit_event("phase_start", "📄 Phase 1: Extracting text from PDFs...", 5)

        resume_text = extract_text_from_pdf_bytes(resume_bytes)
        job.emit_event("step", f"✅ Resume extracted ({len(resume_text)} characters)", 10)

        jd_text = extract_text_from_pdf_bytes(jd_bytes)
        job.emit_event("step", f"✅ Job description extracted ({len(jd_text)} characters)", 15)

        parsed_data = identify_company_and_role(resume_text, jd_text)
        job.parsed_data = parsed_data

        company = parsed_data["jd"].get("company", "Unknown Company")
        role = parsed_data["jd"].get("role", "Unknown Role")
        candidate = parsed_data["resume"].get("name", "Candidate")

        job.emit_event("step", f"🎯 Target: {company} — {role}", 18)
        job.emit_event("step", f"👤 Candidate: {candidate}", 20)

        # ══════════════════════════════════════════
        # STAGE 2: RESEARCH
        # ══════════════════════════════════════════
        job.status = JobStatus.RESEARCHING
        job.emit_event("phase_start", "🔍 Phase 2: Deep company investigation...", 22)

        # Initialize Unified AI Client
        import config
        from agents.ai_client import AIClient
        
        provider = config.AI_PROVIDER
        model_name = config.MODELS.get(provider)
        
        # Get correct key based on provider
        if provider == "groq":
            api_key = config.GROQ_API_KEY
        elif provider == "openai":
            api_key = config.OPENAI_API_KEY
        elif provider == "gemini":
            api_key = config.GEMINI_API_KEY
        elif provider == "openrouter":
            api_key = config.OPENROUTER_API_KEY
        else:
            raise ValueError(f"Unknown AI Provider: {provider}")

        if not api_key:
            job.emit_event("error", f"❌ API Key not configure for provider: {provider}. Please check config.py", 100)
            job.status = JobStatus.ERROR
            job.error = f"Missing API key for {provider}"
            return

        ai_client = AIClient(provider=provider, api_key=api_key, model=model_name)

        # Run research agent
        researcher = ResearchAgent(ai_client)

        def research_progress(msg, pct):
            # Scale research progress to 22-60% of total
            scaled = 22 + (pct / 100) * 38
            job.emit_event("step", f"🔎 {msg}", scaled)

        research_results = researcher.research_company(
            company, role, jd_text, 
            progress_callback=research_progress
        )
        job.research_results = research_results

        job.emit_event("step", "✅ Research complete — 5 intelligence categories gathered", 60)

        # Cooldown before report generation to respect rate limits
        job.emit_event("step", "⏳ Cooling down before report generation (rate limit buffer)...", 61)
        time.sleep(10)

        # ══════════════════════════════════════════
        # STAGE 3: ANALYSIS & REPORT GENERATION
        # ══════════════════════════════════════════
        job.status = JobStatus.GENERATING
        job.emit_event("phase_start", "📊 Phase 3: Generating strategic interview script...", 62)

        report_gen = ReportGenerator(ai_client)

        def gen_progress(msg, pct):
            scaled = 62 + (pct / 100) * 35
            job.emit_event("step", f"✍️ {msg}", scaled)

        report_md = report_gen.generate_report(
            parsed_data, research_results,
            progress_callback=gen_progress
        )

        job.report_md = report_md
        job.report_html = report_gen.report_to_html(report_md)

        # ══════════════════════════════════════════
        # COMPLETE
        # ══════════════════════════════════════════
        job.status = JobStatus.COMPLETE
        job.emit_event("complete", "🎯 Interview audit complete! Your strategic script is ready.", 100)

    except Exception as e:
        job.status = JobStatus.ERROR
        job.error = str(e)
        job.emit_event("error", f"❌ Error: {str(e)}", job.progress)


def start_pipeline(job_id, resume_bytes, jd_bytes):
    """Start the pipeline in a background thread."""
    thread = threading.Thread(
        target=run_pipeline,
        args=(job_id, resume_bytes, jd_bytes),
        daemon=True
    )
    thread.start()
    return thread
