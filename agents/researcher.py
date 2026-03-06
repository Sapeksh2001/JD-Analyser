"""
Web Research Agent — Performs targeted web searches to gather company intelligence.
Uses Google Custom Search JSON API or falls back to Google Gemini's grounding.
"""
import json
import time

class ResearchAgent:
    """Agent that conducts web research on a target company."""

    def __init__(self, ai_client):
        self.client = ai_client
        self.results = {}

    def research_company(self, company_name, role, jd_text, progress_callback=None):
        """
        Conduct comprehensive research on the target company.
        Returns structured research data.
        """
        # Reset quota tracking for this new run
        reset_quota_flag()

        research_topics = [
            {
                "id": "financials",
                "label": "Financial & Structural Health",
                "prompt": f"""You are a corporate investigator. Research {company_name} and provide a detailed financial analysis.
                
Include:
- Revenue and profit for the last 2-3 fiscal years with specific numbers
- Whether the company is public/private, any recent funding rounds
- Market position and competitive landscape
- Any recent layoffs, restructuring, or major organizational changes
- Key business challenges or opportunities

Based on this job description context:
{jd_text[:2000]}

Respond in JSON format with keys: revenue, profit, market_status, recent_changes, business_challenges, overall_health_rating (1-10).
Be specific with numbers and dates. If you don't have exact data, provide the best available estimates and note them as estimates."""
            },
            {
                "id": "culture",
                "label": "Culture & Sentiment Analysis",
                "prompt": f"""You are a corporate investigator analyzing employee sentiment at {company_name}.

Research and provide:
- Overall employee satisfaction trends (Glassdoor/Indeed ratings if known)
- Common complaints from employees (especially in engineering/IT roles)
- Work-life balance reputation
- Management style complaints
- Specific issues related to the {role} role or similar positions
- Any reports of toxic culture, long hours, or burnout
- Promotion speed and career growth feedback

Based on job context:
{jd_text[:1500]}

Respond in JSON format with keys: overall_rating (out of 5), positive_signals (list), negative_signals (list), red_flags (list), promotion_speed, work_life_balance_rating (1-10), culture_summary."""
            },
            {
                "id": "tenure",
                "label": "Tenure & Headcount Analysis",
                "prompt": f"""You are a corporate investigator analyzing hiring patterns at {company_name} for the role: {role}.

Determine:
- Is this likely a backfill (replacing someone who left) or new headcount (growth)?
- What is the average tenure of employees in similar roles?
- What is the turnover rate in the department?
- How many similar positions are being hired for simultaneously?
- What is driving this hiring (expansion, attrition, new projects)?

Based on job description:
{jd_text[:2000]}

Respond in JSON format with keys: headcount_type (backfill/growth/unclear), avg_tenure, turnover_assessment, num_positions, hiring_driver, risk_level (low/medium/high)."""
            },
            {
                "id": "tech_stack",
                "label": "Technology Stack & Engineering Culture",
                "prompt": f"""You are a technical investigator analyzing the engineering culture at {company_name}.

Research:
- Known technology stack (languages, frameworks, databases, cloud providers)
- Engineering practices (CI/CD, code review, testing culture)
- Tech debt reputation
- Innovation vs maintenance balance
- On-call culture and incident management
- Deploy frequency and ownership model
- Any known technical challenges or modernization efforts

Based on job description:
{jd_text[:2000]}

Respond in JSON format with keys: tech_stack (list), engineering_practices, tech_debt_assessment, deploy_culture, oncall_culture, innovation_score (1-10), technical_challenges (list)."""
            },
            {
                "id": "compensation",
                "label": "Compensation Analysis",
                "prompt": f"""You are a compensation analyst researching pay at {company_name} for the role: {role}.

Research:
- Salary ranges for this specific role and level
- How compensation compares to market/industry average
- Bonus structure and variable pay
- Benefits and perks
- Pay progression over time
- Any reports of compensation stagnation

Based on job description:
{jd_text[:2000]}

Respond in JSON format with keys: salary_range, market_comparison, bonus_structure, benefits (list), pay_progression, compensation_rating (1-10), notes."""
            }
        ]

        for i, topic in enumerate(research_topics):
            if progress_callback:
                progress_callback(f"Researching: {topic['label']}...", (i + 1) / len(research_topics) * 100)

            try:
                response_text = self.client.generate(topic["prompt"])

                # Try to parse JSON from the response
                json_match = extract_json(response_text)
                if json_match:
                    self.results[topic["id"]] = json_match
                else:
                    self.results[topic["id"]] = {"raw_response": response_text}

            except Exception as e:
                error_msg = str(e)
                self.results[topic["id"]] = {"error": error_msg}

                # If connection flat out fails, we continue trying others
                if progress_callback:
                    progress_callback(f"⚠️ Error on {topic['label']}: {error_msg[:100]}", 90)

            # Let the AI client handle any required rate delays
            self.client.delay()

        return self.results


def extract_json(text):
    """Try to extract JSON from a text response."""
    # Try to find JSON block
    json_patterns = [
        r'```json\s*(.*?)\s*```',
        r'```\s*(.*?)\s*```',
        r'\{.*\}'
    ]

    import re
    for pattern in json_patterns:
        matches = re.findall(pattern, text, re.DOTALL)
        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue

    # Try the whole text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None
