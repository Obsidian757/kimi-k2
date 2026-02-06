# AI Consultant Agent with Google ADK

A business consultant agent powered by Google's Agent Development Kit (ADK) and Gemini 3 Pro that provides market analysis, competitive intelligence, financial benchmarking, trend forecasting, and strategic recommendations backed by real-time web research.

## What Changed (2026 Update)

| Area | Before | After |
|------|--------|-------|
| **LLM** | Gemini 2.5 Flash | Gemini 3 Pro (enhanced reasoning, multimodal) |
| **Search** | Perplexity `sonar` | Perplexity `sonar-pro` with focus filters and recency controls |
| **Tools** | 3 (search, market analysis, recommendations) | 6 (+ competitive intelligence, financial benchmarking, trend forecasting) |
| **Architecture** | Single agent | Root agent + 3 specialist sub-agents (research, analysis, strategy) |
| **Market Analysis** | Basic keyword matching | Industry-specific insights covering SaaS, e-commerce, healthcare, fintech, AI/ML |
| **Financial Analysis** | None | Business-model-specific benchmarks (SaaS, marketplace, e-commerce, API) with AI-specific metrics |
| **Competitive Intel** | None | Porter's Five Forces, moat analysis, value chain assessment |
| **Trend Forecasting** | None | AI megatrend analysis with strategic implications |
| **Recommendations** | Generic | Stage-calibrated (ideation, MVP, growth, scale) with AI-native guidance |
| **ADK version** | >=1.5.0 | >=1.6.0 |

## Features

- **Real-time Web Research**: Perplexity AI `sonar-pro` with domain-specific search focus (business, technology, finance)
- **Market Analysis**: Structured insights with TAM/SAM/SOM frameworks and industry-specific coverage
- **Competitive Intelligence**: Porter's Five Forces, moat analysis, and value chain assessment
- **Financial Benchmarking**: Business-model-specific KPIs and benchmarks with AI-specific metrics
- **Trend Forecasting**: AI megatrend analysis with industry-specific strategic implications
- **Strategic Recommendations**: Stage-calibrated action plans with prioritised items
- **Sub-Agent Architecture**: Specialist agents for research, analysis, and strategy that can be composed into workflows
- **Interactive UI**: Google ADK web interface for consultation sessions

## Architecture

```
root_agent (ai_consultant_agent)
  |-- All 6 tools available for flexible consultation
  |
  |-- research_agent     -> Perplexity search specialist
  |-- analysis_agent     -> Market, competitive, financial, and trend analysis
  |-- strategy_agent     -> Strategic recommendations and action plans
```

The root agent handles general consultations using all tools directly. The sub-agents can be composed into ADK workflow agents (Sequential, Parallel) for structured multi-phase analysis.

## Requirements

- Python 3.10+
- Google API key (for Gemini 3 Pro)
- Perplexity API key (for real-time web search)
- Required Python packages (see `requirements.txt`)

## Installation

1. Clone this repository:
   ```bash
   git clone <repository-url>
   cd advanced_ai_agents/single_agent_apps/ai_consultant_agent
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Set your API keys:
   ```bash
   export GOOGLE_API_KEY=your-google-api-key
   export PERPLEXITY_API_KEY=your-perplexity-api-key
   ```

2. Start the Google ADK web interface:
   ```bash
   adk web .
   ```

3. Open `http://localhost:8000` and select the `ai_consultant_agent`

4. Start your consultation

## Example Queries

**Market entry:**
- "I want to launch an AI-native SaaS startup for healthcare compliance"
- "Should I expand my retail business to AI-powered e-commerce?"

**Competitive analysis:**
- "Analyse the competitive landscape for developer tools in the AI coding space"
- "What moats do the leading fintech companies have?"

**Financial planning:**
- "What are the financial benchmarks for a Series A SaaS company?"
- "How should I price my AI API product?"

**Trend analysis:**
- "Forecast AI trends affecting the fintech industry over the next 12 months"
- "What emerging technologies should a healthcare startup watch?"

**Strategic planning:**
- "We're at MVP stage with a marketplace for AI freelancers - what should our growth strategy be?"
- "How should we position against incumbents adding AI features?"

## Tools

| Tool | Purpose |
|------|---------|
| `perplexity_search` | Real-time web research with `sonar-pro`, focus filters (business/technology/finance), and recency controls |
| `analyze_market_data` | Structured market analysis with industry-specific insights and TAM/SAM/SOM framework |
| `generate_strategic_recommendations` | Stage-calibrated strategic recommendations with prioritised action items |
| `analyze_competitive_landscape` | Porter's Five Forces, moat analysis, and competitive positioning framework |
| `analyze_financial_metrics` | Business-model-specific financial benchmarks, KPIs, and funding guidance |
| `forecast_industry_trends` | AI megatrend analysis with industry-specific strategic implications |

## Technical Details

Built on Google ADK's `LlmAgent` framework using Gemini 3 Pro, which provides enhanced reasoning capabilities that reduce the need for rigid prompt engineering. The agent uses a structured consultation workflow (Understand -> Research -> Analyse -> Forecast -> Recommend -> Synthesise) to deliver comprehensive, evidence-based business consultation.

Key architectural decisions:
- **Sub-agent specialization**: Research, analysis, and strategy agents can be composed into ADK workflow agents for structured pipelines
- **Safe tool wrappers**: All tools are wrapped to handle bytes serialization and exceptions gracefully
- **Focus-aware search**: Perplexity searches are tagged with domain focus (business, technology, finance) for more relevant results
- **Stage-calibrated recommendations**: Advice is tailored to business stage (ideation, MVP, growth, scale)

## n8n Workflow: 12th House AI Strategy Consultant

An alternative deployment as an **n8n automation** that implements the Problem-First Framework for 12th House AI. This version:

- Runs as a webhook-triggered workflow (no Python runtime needed)
- Uses Claude Sonnet 4.5 for multi-step analysis (context extraction, pain point identification, opportunity evaluation, report generation)
- Runs two Perplexity sonar-pro searches in parallel (market research + AI opportunity research)
- Outputs a structured consultation report following the 12th House AI format
- Optionally logs consultations to Google Sheets

See [`n8n_workflow/README.md`](n8n_workflow/README.md) for setup instructions and API documentation.

```
POST /webhook/ai-strategy-consultation
  -> Extract Context (Claude) -> Research (Perplexity x2 parallel)
  -> Pain Points & Opportunities (Claude) -> Final Report (Claude)
  -> JSON Response + Google Sheets log
```

## Evaluation and Testing

The agent supports ADK's built-in evaluation features:
- Session tracking for consultation history
- Test case creation from successful consultations
- Performance monitoring across tools and sub-agents
- Custom evaluation metrics for consultation quality
