"""
JD Analyser — Flask Server
Automated Interview Reverse-Engineering Tool

API Endpoints:
- POST /api/analyze       — Upload resume + JD PDFs, start analysis
- GET  /api/status/<id>   — SSE stream for live progress
- GET  /api/report/<id>   — Get completed report (markdown/html)
- GET  /api/report/<id>/pdf — Download report as PDF
"""
from flask import Flask, request, jsonify, Response, send_from_directory, stream_with_context
from flask_cors import CORS
import json
import time
import os

from agents.orchestrator import create_job, get_job, start_pipeline
from config import GEMINI_API_KEY

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0


@app.after_request
def add_no_cache_headers(response):
    """Prevent browser from caching static files during development."""
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

# ─────────────────────────────────────────────
# ROUTES: Static files
# ─────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')


@app.route('/guide')
def guide():
    """Serve the shareable guide page (save as PDF from browser)."""
    return send_from_directory('.', 'guide.html')


# ─────────────────────────────────────────────
# API: Start Analysis
# ─────────────────────────────────────────────

@app.route('/api/analyze', methods=['POST'])
def analyze():
    """Accept resume + JD PDFs and start the analysis pipeline."""
    
    # Check for files
    if 'resume' not in request.files or 'jd' not in request.files:
        return jsonify({"error": "Both resume and JD PDF files are required"}), 400

    resume_file = request.files['resume']
    jd_file = request.files['jd']

    if not resume_file.filename.lower().endswith('.pdf'):
        return jsonify({"error": "Resume must be a PDF file"}), 400
    if not jd_file.filename.lower().endswith('.pdf'):
        return jsonify({"error": "JD must be a PDF file"}), 400

    # Read file bytes
    resume_bytes = resume_file.read()
    jd_bytes = jd_file.read()

    if len(resume_bytes) == 0 or len(jd_bytes) == 0:
        return jsonify({"error": "One or both files are empty"}), 400

    # Create job and start pipeline
    job = create_job()
    start_pipeline(job.id, resume_bytes, jd_bytes)

    return jsonify({
        "job_id": job.id,
        "status": "started",
        "message": "Analysis pipeline started"
    })


# ─────────────────────────────────────────────
# API: SSE Progress Stream
# ─────────────────────────────────────────────

@app.route('/api/status/<job_id>')
def status_stream(job_id):
    """Server-Sent Events stream for live progress updates."""
    
    def generate():
        last_event_count = 0
        timeout = 300  # 5 minute timeout
        start_time = time.time()

        while True:
            job = get_job(job_id)
            if not job:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Job not found'})}\n\n"
                break

            # Send new events
            current_events = job.events
            if len(current_events) > last_event_count:
                for event in current_events[last_event_count:]:
                    yield f"data: {json.dumps(event)}\n\n"
                last_event_count = len(current_events)

            # Check if complete or error
            if job.status in ("complete", "error"):
                status_data = {
                    "type": "final_status",
                    "status": job.status,
                    "progress": job.progress,
                    "has_report": bool(job.report_md),
                    "error": job.error
                }
                yield f"data: {json.dumps(status_data)}\n\n"
                break

            # Timeout check
            if time.time() - start_time > timeout:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Timeout'})}\n\n"
                break

            time.sleep(0.5)

    return Response(
        stream_with_context(generate()),
        content_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive'
        }
    )


# ─────────────────────────────────────────────
# API: Get Report
# ─────────────────────────────────────────────

@app.route('/api/report/<job_id>')
def get_report(job_id):
    """Return the completed report."""
    job = get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404

    if job.status != "complete":
        return jsonify({
            "error": "Report not ready",
            "status": job.status,
            "progress": job.progress
        }), 202

    fmt = request.args.get('format', 'markdown')
    
    if fmt == 'html':
        return jsonify({
            "report": job.report_html,
            "format": "html"
        })
    else:
        return jsonify({
            "report": job.report_md,
            "format": "markdown"
        })


# ─────────────────────────────────────────────
# API: Download Report as PDF
# ─────────────────────────────────────────────

@app.route('/api/report/<job_id>/pdf')
def get_report_pdf(job_id):
    """Return the report as a downloadable PDF."""
    job = get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404

    if job.status != "complete":
        return jsonify({"error": "Report not ready"}), 202

    from agents.report_generator import ReportGenerator
    report_gen = ReportGenerator(None)
    pdf_html = report_gen.report_to_pdf_html(job.report_md)

    try:
        from weasyprint import HTML
        pdf_bytes = HTML(string=pdf_html).write_pdf()
        
        return Response(
            pdf_bytes,
            mimetype='application/pdf',
            headers={
                'Content-Disposition': f'attachment; filename=interview_audit_{job_id}.pdf'
            }
        )
    except ImportError:
        # Fallback: just return the styled HTML for browser-based PDF printing
        return Response(
            pdf_html,
            mimetype='text/html',
            headers={
                'Content-Disposition': f'inline; filename=interview_audit_{job_id}.html'
            }
        )
    except Exception as e:
        # Fallback to HTML download
        return Response(
            pdf_html,
            mimetype='text/html',
            headers={
                'Content-Disposition': f'inline; filename=interview_audit_{job_id}.html'
            }
        )


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

if __name__ == '__main__':
    os.makedirs('static', exist_ok=True)
    print("\n🔍 JD Analyser — Interview Reverse-Engineering Tool")
    print("   Server starting at http://localhost:5000")
    print("   Upload your Resume + JD to begin the audit.\n")
    app.run(debug=True, port=5000, threaded=True)
