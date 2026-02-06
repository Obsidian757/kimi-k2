# 12th House AI - Strategy Consultant (n8n Workflow)

An n8n automation that implements the **Problem-First Framework** for identifying high-ROI AI implementation opportunities for SMBs and government contractors.

## Workflow Architecture

```
POST /webhook/ai-strategy-consultation
  |
  v
[Validate & Structure Input]
  |
  v
[Input Validation] --fail--> [400 Error Response]
  |
  v
[Step 1: Extract Client Context]  (Claude Sonnet 4.5)
  |
  v
[Parse Context JSON]
  |
  +--parallel--> [Perplexity - Market Research]        (sonar-pro)
  +--parallel--> [Perplexity - AI Opportunity Research] (sonar-pro)
  |
  v
[Merge Research Results]
  |
  v
[Steps 2-3: Pain Points & Opportunities]  (Claude Sonnet 4.5)
  |
  v
[Parse Analysis JSON]
  |
  v
[Step 4: Final Report Generation]  (Claude Sonnet 4.5)
  |
  v
[Compile Final Output]
  |
  +---> [Respond - Consultation Report]  (200 JSON)
  +---> [Log to Google Sheets]           (optional)
```

### What Each Step Does

| Step | Model | Purpose |
|------|-------|---------|
| **Step 1** | Claude Sonnet 4.5 | Extracts structured context from raw transcript/notes (company, goals, constraints, stage) |
| **Research** | Perplexity sonar-pro (x2 parallel) | Gathers real-time market data and AI implementation opportunities with citations |
| **Steps 2-3** | Claude Sonnet 4.5 | Identifies pain points with evidence, evaluates AI vs. non-AI solutions, estimates ROI |
| **Step 4** | Claude Sonnet 4.5 | Compiles the full structured consultation report in the 12th House AI format |

## Setup

### Prerequisites

- n8n instance (self-hosted or cloud) v1.30+
- Anthropic API key (for Claude Sonnet 4.5)
- Perplexity API key (for sonar-pro search)
- Google Sheets OAuth2 (optional, for logging)

### 1. Import the Workflow

1. Open your n8n instance
2. Go to **Workflows** > **Import from File**
3. Select `12th_house_ai_strategy_consultant.json`

### 2. Configure Credentials

**Anthropic API:**
1. Go to **Settings** > **Credentials** > **Add Credential**
2. Select **Anthropic**
3. Enter your API key
4. Note the credential ID - update `ANTHROPIC_CREDENTIAL_ID` in all 3 Claude nodes

**Perplexity API:**
1. Add a **Header Auth** credential
2. Name: `Perplexity API`
3. Header Name: `Authorization`
4. Header Value: `Bearer pplx-your-key-here`
5. Note the credential ID - update `PERPLEXITY_CREDENTIAL_ID` in both Perplexity nodes

**Google Sheets (optional):**
1. Add a **Google Sheets OAuth2** credential
2. Update the Sheet ID in the "Log to Google Sheets" node
3. Create a sheet named "Consultations" with columns: Timestamp, Client, Industry, Readiness Score, Opportunities Count, Report Preview

### 3. Activate the Workflow

1. Toggle the workflow to **Active**
2. Note the webhook URL shown in the trigger node

## Usage

### API Request

```bash
curl -X POST https://your-n8n-instance.com/webhook/ai-strategy-consultation \
  -H "Content-Type: application/json" \
  -d '{
    "transcript": "Full transcript of client meeting or business description...",
    "client_name": "Acme Corp",
    "industry": "healthcare",
    "company_size": "50 employees",
    "business_stage": "growth",
    "context": "They reached out after seeing our webinar on AI for compliance."
  }'
```

### Input Fields

| Field | Required | Description |
|-------|----------|-------------|
| `transcript` or `notes` or `text` | **Yes** (one of) | Client meeting transcript, notes, or business description |
| `client_name` | No | Company or client name |
| `industry` | No | Primary industry vertical |
| `company_size` | No | Employee count or revenue range |
| `business_stage` | No | ideation, mvp, growth, or scale |
| `context` | No | Additional context about the engagement |

### Response Format

```json
{
  "success": true,
  "report": "## CLIENT SUMMARY\n\n**Company:** Acme Corp\n...",
  "client_summary": {
    "company": "Acme Corp",
    "industry": "healthcare",
    "stated_goals": ["..."],
    "known_constraints": ["..."]
  },
  "structured_analysis": {
    "pain_points": [...],
    "ai_opportunities": [...],
    "non_ai_recommendations": [...]
  },
  "citations": ["https://...", "https://..."],
  "metadata": {
    "generated_at": "2026-02-06T...",
    "model": "claude-sonnet-4-5-20250929",
    "research_model": "perplexity-sonar-pro",
    "workflow_version": "1.0.0",
    "methodology": "12th House AI - Problem-First Framework"
  }
}
```

The `report` field contains the full markdown report following the 12th House AI output format. The `structured_analysis` field contains the machine-readable analysis data for further processing.

## Methodology: Problem-First Framework

The workflow enforces these rules at every step:

1. **Verify the problem is clearly defined and measurable** - Step 1 extracts only what the client actually said
2. **Confirm real business pain** - Steps 2-3 require evidence from the transcript for each pain point
3. **Check simpler solutions first** - The AI evaluator explicitly considers non-AI alternatives
4. **Only recommend AI if 3x+ ROI over alternatives** - ROI estimates are conservative and flagged when baselines are missing

### What Won't Happen

- The workflow will not invent processes the client didn't mention
- It will not fabricate ROI numbers without baseline data
- It will not recommend AI when a spreadsheet or process change would work
- It will not present assumptions as facts - they're flagged explicitly

## Extending the Workflow

### Add Slack Notification

Connect a Slack node after "Compile Final Output" to post a summary to a channel when a new consultation is completed.

### Add CRM Integration

Connect a HubSpot/Salesforce node after "Should Log?" to create or update a deal record with the consultation results.

### Add Email Delivery

Connect a Send Email node after "Compile Final Output" to email the report to the consultant and/or client.

### Add PDF Generation

Route the markdown report through an HTML-to-PDF converter node to generate a branded consultation report.

### Batch Processing

Replace the Webhook trigger with a Schedule trigger + Google Sheets read node to process multiple client inputs on a schedule.

## Cost Estimates

Per consultation (approximate):

| Component | Cost |
|-----------|------|
| Claude Sonnet 4.5 x3 calls | ~$0.10-0.30 |
| Perplexity sonar-pro x2 calls | ~$0.10-0.20 |
| **Total per consultation** | **~$0.20-0.50** |

Costs depend on transcript length and analysis depth. Government contractor consultations with extensive compliance requirements may run toward the higher end.
