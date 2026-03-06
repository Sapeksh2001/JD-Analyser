/**
 * JD Analyser — Frontend Application
 * Handles file uploads, SSE progress streaming, and report rendering.
 */

// ─── State ──────────────────────────────────────
let resumeFile = null;
let jdFile = null;
let currentJobId = null;
let eventSource = null;

// ─── DOM Elements ───────────────────────────────
// Note: API key is stored server-side in config.py

const resumeInput = document.getElementById('resume-input');
const jdInput = document.getElementById('jd-input');
const resumeZone = document.getElementById('resume-zone');
const jdZone = document.getElementById('jd-zone');
const resumeFilename = document.getElementById('resume-filename');
const jdFilename = document.getElementById('jd-filename');
const analyzeBtn = document.getElementById('analyze-btn');
const uploadSection = document.getElementById('upload-section');
const pipelineSection = document.getElementById('pipeline-section');
const reportSection = document.getElementById('report-section');
const progressBar = document.getElementById('progress-bar');
const progressStatus = document.getElementById('progress-status');
const progressPct = document.getElementById('progress-pct');
const eventLog = document.getElementById('event-log');
const reportContent = document.getElementById('report-content');
const downloadPdfBtn = document.getElementById('download-pdf-btn');
const printBtn = document.getElementById('print-btn');
const newAnalysisBtn = document.getElementById('new-analysis-btn');
const errorToast = document.getElementById('error-toast');

// ─── Init ───────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    // File inputs
    resumeInput.addEventListener('change', (e) => handleFileSelect(e, 'resume'));
    jdInput.addEventListener('change', (e) => handleFileSelect(e, 'jd'));

    // Drag and drop
    setupDragDrop(resumeZone, resumeInput);
    setupDragDrop(jdZone, jdInput);

    // Analyze button
    analyzeBtn.addEventListener('click', startAnalysis);

    // Report actions
    downloadPdfBtn.addEventListener('click', downloadPdf);
    printBtn.addEventListener('click', printReport);
    newAnalysisBtn.addEventListener('click', resetApp);

    updateAnalyzeBtn();
});

// ─── File Handling ──────────────────────────────
function handleFileSelect(event, type) {
    const file = event.target.files[0];
    if (!file) return;

    if (!file.name.toLowerCase().endsWith('.pdf')) {
        showError('Please select a PDF file');
        return;
    }

    if (type === 'resume') {
        resumeFile = file;
        resumeZone.classList.add('has-file');
        resumeFilename.textContent = file.name;
    } else {
        jdFile = file;
        jdZone.classList.add('has-file');
        jdFilename.textContent = file.name;
    }

    updateAnalyzeBtn();
}

function setupDragDrop(zone, input) {
    zone.addEventListener('dragover', (e) => {
        e.preventDefault();
        zone.classList.add('dragover');
    });

    zone.addEventListener('dragleave', () => {
        zone.classList.remove('dragover');
    });

    zone.addEventListener('drop', (e) => {
        e.preventDefault();
        zone.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            // Create a new DataTransfer to set files
            const dt = new DataTransfer();
            dt.items.add(files[0]);
            input.files = dt.files;
            input.dispatchEvent(new Event('change'));
        }
    });
}

function updateAnalyzeBtn() {
    const hasFiles = resumeFile && jdFile;
    analyzeBtn.disabled = !hasFiles;
}

// ─── Analysis ───────────────────────────────────
async function startAnalysis() {
    if (!resumeFile || !jdFile) return;

    // Build FormData
    const formData = new FormData();
    formData.append('resume', resumeFile);
    formData.append('jd', jdFile);

    // Disable button & show pipeline
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = '⏳ Starting pipeline...';
    pipelineSection.classList.add('active');
    eventLog.innerHTML = '';

    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            showError(data.error || 'Failed to start analysis');
            analyzeBtn.disabled = false;
            analyzeBtn.textContent = '🔍 Start Deep Audit';
            return;
        }

        currentJobId = data.job_id;
        connectSSE(data.job_id);

    } catch (err) {
        showError('Failed to connect to server: ' + err.message);
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = '🔍 Start Deep Audit';
    }
}

// ─── SSE Progress Stream ────────────────────────
function connectSSE(jobId) {
    eventSource = new EventSource(`/api/status/${jobId}`);

    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);

        if (data.type === 'error') {
            showError(data.message);
            eventSource.close();
            analyzeBtn.disabled = false;
            analyzeBtn.textContent = '🔍 Start Deep Audit';
            return;
        }

        // Update progress
        if (data.progress !== undefined) {
            progressBar.style.width = `${Math.round(data.progress)}%`;
            progressPct.textContent = `${Math.round(data.progress)}%`;
        }

        if (data.message) {
            progressStatus.textContent = data.message;
            addEventToLog(data);
        }

        // Check for completion
        if (data.type === 'final_status') {
            eventSource.close();

            if (data.has_report) {
                // Report exists (even if some stages had errors)
                loadReport(jobId);
            } else if (data.status === 'error') {
                showError(data.error || 'Analysis failed');
                analyzeBtn.disabled = false;
                analyzeBtn.textContent = '🔍 Start Deep Audit';
            } else {
                // Complete but no report flag — try loading anyway
                loadReport(jobId);
            }
        }
    };

    eventSource.onerror = () => {
        eventSource.close();
        // When SSE connection drops, try to poll for the report
        setTimeout(() => pollForReport(jobId), 1500);
    };
}

// Fallback: poll the report endpoint when SSE drops
function pollForReport(jobId) {
    fetch(`/api/report/${jobId}?format=markdown`)
        .then(res => {
            if (res.ok) return res.json();
            if (res.status === 202) {
                // Not ready yet — try again
                setTimeout(() => pollForReport(jobId), 2000);
                return null;
            }
            throw new Error('Report not available');
        })
        .then(data => {
            if (data && data.report) {
                renderMarkdown(data.report);
                pipelineSection.classList.remove('active');
                reportSection.classList.add('active');
                uploadSection.style.display = 'none';
            }
        })
        .catch(() => {
            showError('Connection lost. Click "New Analysis" to try again.');
            analyzeBtn.disabled = false;
            analyzeBtn.textContent = '🔍 Start Deep Audit';
        });
}

function addEventToLog(data) {
    const item = document.createElement('div');
    item.className = `event-item ${data.type || ''}`;

    const time = new Date().toLocaleTimeString('en-US', {
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });

    item.innerHTML = `
        <span class="event-time">${time}</span>
        <span>${data.message}</span>
    `;

    eventLog.appendChild(item);
    eventLog.scrollTop = eventLog.scrollHeight;
}

// ─── Report Loading ─────────────────────────────
async function loadReport(jobId) {
    try {
        const response = await fetch(`/api/report/${jobId}?format=markdown`);
        const data = await response.json();

        if (data.report) {
            renderMarkdown(data.report);
            pipelineSection.classList.remove('active');
            reportSection.classList.add('active');
            uploadSection.style.display = 'none';
        }
    } catch (err) {
        showError('Failed to load report: ' + err.message);
    }
}

function renderMarkdown(md) {
    // Simple markdown to HTML conversion for the client
    let html = md;

    // Headers
    html = html.replace(/^#### (.*$)/gm, '<h4>$1</h4>');
    html = html.replace(/^### (.*$)/gm, '<h3>$1</h3>');
    html = html.replace(/^## (.*$)/gm, '<h2>$1</h2>');
    html = html.replace(/^# (.*$)/gm, '<h1>$1</h1>');

    // Bold and italic
    html = html.replace(/\*\*\*(.*?)\*\*\*/g, '<strong><em>$1</em></strong>');
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');

    // Code blocks
    html = html.replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code class="lang-$1">$2</code></pre>');
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>');

    // Blockquotes (handle multi-line and special callouts)
    html = html.replace(/^> \[!(WARNING|IMPORTANT|CAUTION|NOTE|TIP)\]\n((?:^>.*\n?)*)/gm, (match, type, content) => {
        const cleanContent = content.replace(/^> ?/gm, '').trim();
        const icons = { WARNING: '⚠️', IMPORTANT: '❗', CAUTION: '🔴', NOTE: '💡', TIP: '💡' };
        return `<blockquote><strong>${icons[type] || ''} ${type}:</strong> ${cleanContent}</blockquote>`;
    });
    html = html.replace(/^> (.*$)/gm, '<blockquote>$1</blockquote>');
    // Merge consecutive blockquotes
    html = html.replace(/<\/blockquote>\n<blockquote>/g, '<br>');

    // Tables
    html = html.replace(/^\|(.+)\|\n\|[-| :]+\|\n((?:\|.+\|\n?)*)/gm, (match, headerRow, bodyRows) => {
        const headers = headerRow.split('|').map(h => h.trim()).filter(h => h);
        const rows = bodyRows.trim().split('\n').map(row =>
            row.split('|').map(c => c.trim()).filter(c => c)
        );

        let table = '<table><thead><tr>';
        headers.forEach(h => table += `<th>${h}</th>`);
        table += '</tr></thead><tbody>';
        rows.forEach(row => {
            table += '<tr>';
            row.forEach(cell => table += `<td>${cell}</td>`);
            table += '</tr>';
        });
        table += '</tbody></table>';
        return table;
    });

    // Horizontal rules
    html = html.replace(/^---+$/gm, '<hr>');

    // Unordered lists
    html = html.replace(/^[-*] (.*$)/gm, '<li>$1</li>');
    html = html.replace(/(<li>.*<\/li>\n?)+/g, '<ul>$&</ul>');

    // Line breaks and paragraphs
    html = html.replace(/\n\n/g, '</p><p>');
    html = html.replace(/\n/g, '<br>');

    // Wrap in paragraph if not already
    if (!html.startsWith('<')) {
        html = '<p>' + html + '</p>';
    }

    // Clean up empty paragraphs
    html = html.replace(/<p>\s*<\/p>/g, '');
    html = html.replace(/<p>(<h[1-4]>)/g, '$1');
    html = html.replace(/(<\/h[1-4]>)<\/p>/g, '$1');
    html = html.replace(/<p>(<table>)/g, '$1');
    html = html.replace(/(<\/table>)<\/p>/g, '$1');
    html = html.replace(/<p>(<blockquote>)/g, '$1');
    html = html.replace(/(<\/blockquote>)<\/p>/g, '$1');
    html = html.replace(/<p>(<ul>)/g, '$1');
    html = html.replace(/(<\/ul>)<\/p>/g, '$1');
    html = html.replace(/<p>(<hr>)/g, '$1');
    html = html.replace(/(<hr>)<\/p>/g, '$1');
    html = html.replace(/<p>(<pre>)/g, '$1');
    html = html.replace(/(<\/pre>)<\/p>/g, '$1');

    reportContent.innerHTML = html;
}

// ─── PDF Download ───────────────────────────────
function downloadPdf() {
    if (!currentJobId) return;

    // Try server-side PDF first
    const link = document.createElement('a');
    link.href = `/api/report/${currentJobId}/pdf`;
    link.download = `interview_audit_${currentJobId}.pdf`;
    link.target = '_blank';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

function printReport() {
    if (!currentJobId) return;

    // Open the PDF HTML in a new tab for printing
    const printWindow = window.open(`/api/report/${currentJobId}/pdf`, '_blank');
    if (printWindow) {
        printWindow.onload = () => {
            printWindow.print();
        };
    }
}

// ─── Reset ──────────────────────────────────────
function resetApp() {
    // Reset state
    resumeFile = null;
    jdFile = null;
    currentJobId = null;

    if (eventSource) {
        eventSource.close();
        eventSource = null;
    }

    // Reset UI
    resumeZone.classList.remove('has-file');
    jdZone.classList.remove('has-file');
    resumeFilename.textContent = '';
    jdFilename.textContent = '';
    resumeInput.value = '';
    jdInput.value = '';
    analyzeBtn.textContent = '🔍 Start Deep Audit';
    analyzeBtn.disabled = true;
    progressBar.style.width = '0%';
    progressPct.textContent = '0%';
    progressStatus.textContent = 'Initializing...';
    eventLog.innerHTML = '';
    reportContent.innerHTML = '';

    // Show/hide sections
    uploadSection.style.display = '';
    pipelineSection.classList.remove('active');
    reportSection.classList.remove('active');

    updateAnalyzeBtn();
}

// ─── Error Handling ─────────────────────────────
function showError(message) {
    errorToast.textContent = message;
    errorToast.classList.add('visible');
    setTimeout(() => {
        errorToast.classList.remove('visible');
    }, 5000);
}
