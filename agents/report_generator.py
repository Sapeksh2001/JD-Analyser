"""
Report Generator Agent — Synthesizes all research data into a comprehensive
interview audit and strategy report using Gemini AI.
"""
import markdown
import json


class ReportGenerator:
    """Generates the final interview audit report."""

    def __init__(self, gemini_model):
        self.model = gemini_model

    def generate_report(self, parsed_data, research_results, progress_callback=None):
        """
        Generate the full interview audit & strategy report.
        
        Args:
            parsed_data: Dict with resume and JD parsed data
            research_results: Dict with research findings from ResearchAgent
            progress_callback: Function to emit progress updates
        
        Returns:
            Markdown string of the complete report
        """
        if progress_callback:
            progress_callback("Generating investigation report...", 10)

        resume_text = parsed_data.get("resume_text", "")
        jd_text = parsed_data.get("jd_text", "")
        resume_info = parsed_data.get("resume", {})
        jd_info = parsed_data.get("jd", {})

        # Build context from research
        research_context = self._format_research_context(research_results)

        # Generate the full report via Gemini
        prompt = f"""You are a Strategic Career Consultant and Corporate Investigator. 
Your goal is to help a candidate "Reverse Engineer" their upcoming interview by treating the company as a vendor being audited.

## CANDIDATE'S RESUME:
{resume_text[:3000]}

## JOB DESCRIPTION:
{jd_text[:3000]}

## RESEARCH DATA COLLECTED:
{research_context}

## YOUR TASK:
Generate a comprehensive "Deep Audit & High-Leverage Interview Script" in well-formatted Markdown.

The report MUST include these exact sections:

# 🔍 [Company Name] [Role] — Deep Audit & High-Leverage Interview Script

Add a metadata block with: Target company/role, Candidate name, Date of analysis.

---

## Phase 1: The Investigation

### 1. Tenure & Headcount Analysis
- Create a table with columns: Signal, Finding, Risk Level (use 🟢🟡🔴)
- Determine if this is backfill or growth headcount
- Include average tenure data
- Add a WARNING callout about staffing implications

### 2. Financial & Structural Health
- Create a table showing revenue/profit over recent years
- Identify specific "Product Problems" (scaling issues, legacy debt, etc.)
- Add an IMPORTANT callout about the core product problem

### 3. The Sentiment Delta (Culture Red Flags)
- Create a table with: Source, Signal, Severity columns
- Include data from Glassdoor, Reddit, Indeed, Quora
- Focus on officer/employee ratings discrepancies
- Add a CAUTION callout about the key culture delta

### 4. Compensation Analysis
- Create a table with grade levels, pay scales, CTC
- Note what's negotiable vs fixed
- Include perks and benefits

---

## Phase 2: The Strategy

### 🪤 The "Trap" Questions (5 questions)
For each question:
- Write it in a blockquote (looks professional when rehearsed)
- Add "What this reveals" explanation below
- Questions should force interviewers to disclose internal dysfunction
- Target: understaffing, promotion velocity, build-vs-manage ratio, on-call culture, tech debt

### 🔄 The "Value Pivot"
- Show the WRONG answer with ❌
- Show the RIGHT answer with ✅ in a blockquote
- The answer should position the candidate as an auditor evaluating the company
- Explain "Why this works"

### ⚙️ The Technical Stress Test (5 questions)
For each question:
- Write it in a blockquote
- Add "Why" explanation showing what it probes
- Base questions on their specific tech stack and challenges

### Your Leverage Map
- Create a table showing what makes this candidate the "scarce asset"
- Provide tactical advice for each stage of the interview process

### ⚠️ Risk Summary
- Create a table with: Risk, Probability, Impact, Mitigation columns

### Bottom Line
- One-paragraph verdict: is this company worth the candidate's time?

## CONSTRAINTS:
- Be CLINICAL, DATA-DRIVEN, and SKEPTICAL
- NO generic "be yourself" advice
- Use specific numbers and data points from the research
- Every question should be designed to extract information the company would prefer not to share
- Position the CANDIDATE as the scarce asset, not the company
- Use markdown tables, blockquotes, emojis, and callouts (> [!WARNING], > [!IMPORTANT], > [!CAUTION], > [!NOTE]) for visual clarity
"""

        if progress_callback:
            progress_callback("AI is synthesizing the strategic report...", 40)

        # Let the AI client handle any rate limit delays needed
        self.client.delay()

        try:
            report_md = self.client.generate(prompt)

            if progress_callback:
                progress_callback("Report generated successfully!", 100)

            return report_md

        except Exception as e:
            error_report = f"# ⚠️ Report Generation Error\n\nAn error occurred while generating the report:\n\n```\n{str(e)}\n```\n\n## Raw Research Data\n\n{research_context}"
            if progress_callback:
                progress_callback(f"Error generating report: {str(e)}", 100)
            return error_report

    def _format_research_context(self, research_results):
        """Format research results into a readable context block."""
        context_parts = []

        for topic_id, data in research_results.items():
            context_parts.append(f"### {topic_id.upper()}")
            if isinstance(data, dict):
                if "error" in data:
                    context_parts.append(f"Error during research: {data['error']}")
                elif "raw_response" in data:
                    context_parts.append(data["raw_response"])
                else:
                    context_parts.append(json.dumps(data, indent=2, default=str))
            else:
                context_parts.append(str(data))
            context_parts.append("")

        return "\n".join(context_parts)

    def report_to_html(self, report_md):
        """Convert markdown report to styled HTML."""
        # Convert markdown to HTML
        html = markdown.markdown(
            report_md,
            extensions=['tables', 'fenced_code', 'nl2br']
        )
        return html

    def report_to_pdf_html(self, report_md):
        """Convert markdown report to HTML suitable for PDF generation."""
        html_content = self.report_to_html(report_md)

        styled_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
        
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            color: #1a1a2e;
            line-height: 1.7;
            padding: 40px 50px;
            font-size: 11pt;
            background: #fff;
        }}
        
        h1 {{
            font-size: 22pt;
            font-weight: 700;
            color: #0f0f23;
            margin-bottom: 8px;
            border-bottom: 3px solid #e94560;
            padding-bottom: 12px;
        }}
        
        h2 {{
            font-size: 16pt;
            font-weight: 600;
            color: #16213e;
            margin-top: 28px;
            margin-bottom: 12px;
            border-bottom: 2px solid #eee;
            padding-bottom: 6px;
        }}
        
        h3 {{
            font-size: 13pt;
            font-weight: 600;
            color: #0f3460;
            margin-top: 20px;
            margin-bottom: 8px;
        }}
        
        h4 {{
            font-size: 11pt;
            font-weight: 600;
            color: #333;
            margin-top: 16px;
            margin-bottom: 6px;
        }}
        
        p {{
            margin-bottom: 10px;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 14px 0;
            font-size: 10pt;
        }}
        
        th {{
            background: #16213e;
            color: #fff;
            padding: 10px 14px;
            text-align: left;
            font-weight: 600;
        }}
        
        td {{
            padding: 8px 14px;
            border-bottom: 1px solid #eee;
        }}
        
        tr:nth-child(even) td {{
            background: #f8f9fa;
        }}
        
        blockquote {{
            border-left: 4px solid #e94560;
            padding: 12px 20px;
            margin: 14px 0;
            background: #fef5f7;
            font-style: italic;
            border-radius: 0 8px 8px 0;
        }}
        
        code {{
            background: #f0f0f0;
            padding: 2px 6px;
            border-radius: 4px;
            font-size: 10pt;
        }}
        
        pre {{
            background: #1a1a2e;
            color: #e2e8f0;
            padding: 16px;
            border-radius: 8px;
            overflow-x: auto;
            margin: 12px 0;
        }}
        
        pre code {{
            background: none;
            color: inherit;
        }}
        
        ul, ol {{
            margin: 8px 0 8px 24px;
        }}
        
        li {{
            margin-bottom: 4px;
        }}
        
        strong {{
            color: #0f3460;
        }}
        
        hr {{
            border: none;
            border-top: 2px solid #eee;
            margin: 24px 0;
        }}
        
        .page-break {{
            page-break-after: always;
        }}
    </style>
</head>
<body>
    {html_content}
</body>
</html>"""
        return styled_html
