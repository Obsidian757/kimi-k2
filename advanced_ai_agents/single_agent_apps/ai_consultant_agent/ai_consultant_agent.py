import logging
import json
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
import base64
import requests
import os
from datetime import datetime

# Google ADK imports
from google.adk.agents import LlmAgent, SequentialAgent, ParallelAgent
from google.adk.tools import google_search
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner

# ──────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────
MODEL_ID = "gemini-3-pro"
APP_NAME = "ai_consultant_agent"
USER_ID = "consultant-user"
SESSION_ID = "consultant-session"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────
# Utility helpers
# ──────────────────────────────────────────────────────────────
def sanitize_bytes_for_json(obj: Any) -> Any:
    """Recursively convert bytes objects to strings for JSON serializability."""
    if isinstance(obj, bytes):
        try:
            return obj.decode("utf-8")
        except UnicodeDecodeError:
            return base64.b64encode(obj).decode("ascii")
    elif isinstance(obj, dict):
        return {key: sanitize_bytes_for_json(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_bytes_for_json(item) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(sanitize_bytes_for_json(item) for item in obj)
    return obj


def safe_tool_wrapper(tool_func):
    """Wrapper to ensure tool functions never return bytes and always handle errors."""
    def wrapped_tool(*args, **kwargs):
        try:
            result = tool_func(*args, **kwargs)
            return sanitize_bytes_for_json(result)
        except Exception as e:
            logger.error(f"Error in tool {tool_func.__name__}: {e}")
            return {
                "error": f"Tool execution failed: {str(e)}",
                "tool": tool_func.__name__,
                "status": "error",
            }

    wrapped_tool.__name__ = tool_func.__name__
    wrapped_tool.__doc__ = tool_func.__doc__
    return wrapped_tool


# ──────────────────────────────────────────────────────────────
# Data models
# ──────────────────────────────────────────────────────────────
@dataclass
class MarketInsight:
    """Structure for market research insights."""
    category: str
    finding: str
    confidence: float
    source: str
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class FinancialMetric:
    """Structure for financial analysis data points."""
    metric_name: str
    value: str
    trend: str  # "up", "down", "stable"
    context: str


# ──────────────────────────────────────────────────────────────
# Tool: Perplexity AI Search (upgraded to sonar-pro)
# ──────────────────────────────────────────────────────────────
def perplexity_search(
    query: str,
    search_focus: str = "business",
    system_prompt: str = "Be precise and concise. Focus on business insights, market data, and verifiable facts. Include specific numbers and dates where available.",
) -> Dict[str, Any]:
    """Search the web using Perplexity AI (sonar-pro) for real-time market intelligence.

    Args:
        query: The search query for market/business research.
        search_focus: Focus area - 'business', 'technology', 'finance', or 'general'.
        system_prompt: Custom system instructions for the search.

    Returns:
        Search results with content, citations, and metadata.
    """
    api_key = os.getenv("PERPLEXITY_API_KEY")
    if not api_key:
        return {
            "error": "Perplexity API key not found. Set PERPLEXITY_API_KEY.",
            "query": query,
            "status": "error",
        }

    focus_prompts = {
        "business": "Focus on business strategy, market dynamics, competitive landscape, and growth metrics.",
        "technology": "Focus on technology trends, adoption rates, technical capabilities, and innovation timelines.",
        "finance": "Focus on financial data, revenue figures, funding rounds, valuations, and economic indicators.",
        "general": "Provide comprehensive, well-rounded information with emphasis on accuracy.",
    }
    enriched_prompt = f"{system_prompt} {focus_prompts.get(search_focus, focus_prompts['general'])}"

    try:
        response = requests.post(
            "https://api.perplexity.ai/chat/completions",
            json={
                "model": "sonar-pro",
                "messages": [
                    {"role": "system", "content": enriched_prompt},
                    {"role": "user", "content": query},
                ],
                "search_recency_filter": "month",
                "return_related_questions": True,
            },
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=30,
        )
        response.raise_for_status()
        result = response.json()

        if "choices" in result and result["choices"]:
            return {
                "query": query,
                "search_focus": search_focus,
                "content": result["choices"][0]["message"]["content"],
                "citations": result.get("citations", []),
                "related_questions": result.get("related_questions", []),
                "status": "success",
                "source": "Perplexity AI (sonar-pro)",
                "model": result.get("model", "sonar-pro"),
                "usage": result.get("usage", {}),
            }

        return {
            "error": "No response content found",
            "query": query,
            "status": "error",
        }
    except Exception as e:
        return {"error": str(e), "query": query, "status": "error"}


# ──────────────────────────────────────────────────────────────
# Tool: Market Analysis (expanded)
# ──────────────────────────────────────────────────────────────
def analyze_market_data(
    research_query: str,
    industry: str = "",
    analysis_depth: str = "standard",
) -> Dict[str, Any]:
    """Analyze market data and generate structured business insights.

    Args:
        research_query: The business query to analyze.
        industry: Industry vertical for context (e.g. 'fintech', 'healthtech').
        analysis_depth: 'quick', 'standard', or 'deep' analysis.

    Returns:
        Structured market analysis with insights, TAM/SAM/SOM estimates, and trends.
    """
    insights: List[Dict[str, Any]] = []
    query_lower = research_query.lower()

    # ── Market entry / startup signals ──
    if any(kw in query_lower for kw in ["startup", "launch", "new venture", "founding"]):
        insights.extend([
            MarketInsight("Market Opportunity", "Growing market with moderate competition - validate with Perplexity search for latest data", 0.8, "Market Research").__dict__,
            MarketInsight("Risk Assessment", "Key risks: product-market fit, funding runway, competitive moats", 0.7, "Risk Analysis").__dict__,
            MarketInsight("Go-to-Market", "Recommend lean MVP with early-adopter validation before scaling", 0.9, "Strategic Planning").__dict__,
        ])

    # ── SaaS / software signals ──
    if any(kw in query_lower for kw in ["saas", "software", "platform", "cloud"]):
        insights.extend([
            MarketInsight("Technology Trend", "AI-native SaaS products outpacing traditional cloud solutions in growth", 0.9, "Tech Analysis").__dict__,
            MarketInsight("Customer Behavior", "Businesses prioritise usage-based pricing and AI-augmented workflows", 0.85, "Market Study").__dict__,
            MarketInsight("Competitive Landscape", "Incumbents adding AI features rapidly; differentiation requires vertical specialization", 0.8, "Competitive Intel").__dict__,
        ])

    # ── E-commerce / retail signals ──
    if any(kw in query_lower for kw in ["ecommerce", "e-commerce", "retail", "shop", "store"]):
        insights.extend([
            MarketInsight("Channel Strategy", "Omnichannel presence now table-stakes; AI-personalised experiences drive conversion", 0.85, "Retail Analysis").__dict__,
            MarketInsight("Technology Adoption", "AI-powered inventory management and dynamic pricing widely adopted", 0.8, "Tech Trends").__dict__,
        ])

    # ── Healthcare / biotech signals ──
    if any(kw in query_lower for kw in ["health", "medical", "biotech", "pharma", "clinical"]):
        insights.extend([
            MarketInsight("Regulatory Landscape", "AI-in-healthcare regulations evolving rapidly; FDA pathway for AI/ML devices maturing", 0.75, "Regulatory Analysis").__dict__,
            MarketInsight("Market Growth", "Digital health market expanding with AI diagnostics and remote monitoring", 0.85, "Healthcare Intel").__dict__,
        ])

    # ── Fintech signals ──
    if any(kw in query_lower for kw in ["fintech", "finance", "banking", "payment", "crypto", "defi"]):
        insights.extend([
            MarketInsight("Regulatory Environment", "Embedded finance and open banking APIs creating new market entry points", 0.8, "Fintech Analysis").__dict__,
            MarketInsight("AI Adoption", "AI-driven underwriting, fraud detection, and robo-advisory becoming standard", 0.85, "Technology Trends").__dict__,
        ])

    # ── AI / ML signals ──
    if any(kw in query_lower for kw in ["ai", "machine learning", "llm", "artificial intelligence", "genai"]):
        insights.extend([
            MarketInsight("Market Dynamics", "Enterprise AI adoption accelerating; agentic AI and multimodal systems are frontier capabilities", 0.9, "AI Market Analysis").__dict__,
            MarketInsight("Competitive Landscape", "Open-source models narrowing gap with proprietary; differentiation via data and vertical specialization", 0.85, "Competitive Intel").__dict__,
            MarketInsight("Infrastructure", "GPU costs declining; inference optimization and edge deployment opening new segments", 0.8, "Infrastructure Trends").__dict__,
        ])

    # ── Industry-specific catch-all ──
    if industry and not insights:
        insights.append(
            MarketInsight("Industry Overview", f"{industry} sector shows growth potential - use Perplexity search for latest data", 0.7, "Industry Report").__dict__
        )

    # ── TAM/SAM/SOM framework ──
    market_sizing = {
        "framework": "TAM/SAM/SOM",
        "note": "Use Perplexity search with focus 'finance' to get current market sizing data for your specific segment",
        "methodology": "Bottom-up estimation recommended: identify customer segments, estimate willingness-to-pay, multiply by reachable market",
    }

    depth_label = {"quick": "High-level", "standard": "Standard", "deep": "Comprehensive"}.get(analysis_depth, "Standard")

    return {
        "query": research_query,
        "industry": industry,
        "analysis_depth": depth_label,
        "insights": insights,
        "market_sizing": market_sizing,
        "summary": f"{depth_label} analysis completed for: {research_query}",
        "total_insights": len(insights),
        "timestamp": datetime.utcnow().isoformat(),
    }


# ──────────────────────────────────────────────────────────────
# Tool: Strategic Recommendations (enhanced)
# ──────────────────────────────────────────────────────────────
def generate_strategic_recommendations(
    analysis_data: Dict[str, Any],
    business_stage: str = "growth",
) -> List[Dict[str, Any]]:
    """Generate strategic business recommendations based on market analysis.

    Args:
        analysis_data: Market analysis results from analyze_market_data.
        business_stage: 'ideation', 'mvp', 'growth', or 'scale'.

    Returns:
        Prioritised list of strategic recommendations with action items.
    """
    recommendations: List[Dict[str, Any]] = []
    insights = analysis_data.get("insights", [])
    findings_text = " ".join(i.get("finding", "") for i in insights).lower()

    # ── Market entry recommendations ──
    if any(kw in findings_text for kw in ["startup", "mvp", "launch", "new venture", "market entry"]):
        recommendations.append({
            "category": "Market Entry Strategy",
            "priority": "High",
            "recommendation": "Execute phased market entry with AI-augmented MVP testing",
            "rationale": "Reduces risk and validates product-market fit before committing resources",
            "action_items": [
                "Build AI-powered MVP with core value proposition",
                "Run structured customer discovery with 50+ target users",
                "Implement product analytics and feedback loops from day one",
                "Define clear go/no-go metrics for each phase gate",
            ],
        })

    # ── Technology / SaaS recommendations ──
    if any(kw in findings_text for kw in ["saas", "cloud", "ai-native", "platform"]):
        recommendations.append({
            "category": "Technology & Product Strategy",
            "priority": "High",
            "recommendation": "Build AI-native product architecture with agentic capabilities",
            "rationale": "AI-native products command premium pricing and higher retention vs. bolt-on AI features",
            "action_items": [
                "Design product around AI-first workflows (not AI as add-on)",
                "Implement usage-based pricing aligned with value delivery",
                "Build data moats through proprietary training data and fine-tuning",
                "Integrate multimodal AI capabilities (text, vision, audio) where relevant",
            ],
        })

    # ── Competitive positioning ──
    if any(kw in findings_text for kw in ["competitive", "differentiation", "incumbent"]):
        recommendations.append({
            "category": "Competitive Positioning",
            "priority": "High",
            "recommendation": "Establish defensible moats through vertical specialization and proprietary data",
            "rationale": "Horizontal AI plays face commoditisation; vertical depth creates switching costs",
            "action_items": [
                "Identify 1-2 verticals where domain expertise creates barriers",
                "Build proprietary datasets and fine-tuned models for target verticals",
                "Develop deep integration partnerships within chosen verticals",
                "Create network effects through community or marketplace dynamics",
            ],
        })

    # ── Stage-specific guidance ──
    stage_recommendations = {
        "ideation": {
            "category": "Ideation Stage Guidance",
            "priority": "Medium",
            "recommendation": "Validate problem-solution fit before building",
            "rationale": "Most startups fail from building the wrong thing, not building it wrong",
            "action_items": [
                "Conduct 30+ problem-discovery interviews",
                "Map competitive landscape and identify white space",
                "Build a clickable prototype for early feedback",
                "Test willingness-to-pay with landing page experiments",
            ],
        },
        "mvp": {
            "category": "MVP Stage Guidance",
            "priority": "High",
            "recommendation": "Focus on speed-to-learning, not feature completeness",
            "rationale": "Fastest learning cycle wins in early-stage markets",
            "action_items": [
                "Ship core feature within 4-6 weeks using AI-assisted development",
                "Instrument every user interaction for analytics",
                "Run weekly user feedback sessions",
                "Define north-star metric and track relentlessly",
            ],
        },
        "growth": {
            "category": "Growth Stage Guidance",
            "priority": "High",
            "recommendation": "Systematise acquisition channels and optimise unit economics",
            "rationale": "Sustainable growth requires repeatable, measurable acquisition funnels",
            "action_items": [
                "Identify and double down on top 2 acquisition channels",
                "Implement AI-powered customer success and onboarding",
                "Build self-serve growth loops (referral, content, product-led)",
                "Monitor CAC/LTV ratio and aim for 3:1 minimum",
            ],
        },
        "scale": {
            "category": "Scale Stage Guidance",
            "priority": "High",
            "recommendation": "Invest in platform infrastructure and international expansion",
            "rationale": "Scaling requires operational excellence and broader market reach",
            "action_items": [
                "Build platform/API layer for ecosystem development",
                "Evaluate international markets with highest product-market fit",
                "Implement AI-driven operations for customer support and internal processes",
                "Establish strategic partnerships and integration ecosystem",
            ],
        },
    }
    if business_stage in stage_recommendations:
        recommendations.append(stage_recommendations[business_stage])

    # ── Risk management (always included) ──
    recommendations.append({
        "category": "Risk Management",
        "priority": "High",
        "recommendation": "Implement AI-assisted risk monitoring framework",
        "rationale": "Proactive risk management with real-time monitoring prevents costly surprises",
        "action_items": [
            "Map key business risks across market, technology, regulatory, and operational dimensions",
            "Set up automated monitoring for competitive moves and regulatory changes",
            "Develop scenario plans for top 3 risk events",
            "Review and update risk register quarterly",
        ],
    })

    return recommendations


# ──────────────────────────────────────────────────────────────
# Tool: Competitive Intelligence
# ──────────────────────────────────────────────────────────────
def analyze_competitive_landscape(
    company_or_product: str,
    competitors: str = "",
    industry: str = "",
) -> Dict[str, Any]:
    """Analyse competitive positioning and generate a competitive intelligence report.

    Args:
        company_or_product: The company or product to analyse.
        competitors: Comma-separated list of known competitors (optional).
        industry: Industry vertical for context.

    Returns:
        Competitive analysis framework with positioning recommendations.
    """
    competitor_list = [c.strip() for c in competitors.split(",") if c.strip()] if competitors else []

    return {
        "subject": company_or_product,
        "known_competitors": competitor_list,
        "industry": industry,
        "analysis_framework": {
            "porters_five_forces": {
                "description": "Use Perplexity search to research each force for your specific market",
                "forces": [
                    "Threat of new entrants",
                    "Bargaining power of suppliers",
                    "Bargaining power of buyers",
                    "Threat of substitutes",
                    "Competitive rivalry",
                ],
            },
            "value_chain_analysis": {
                "description": "Map where value is created and captured in your industry",
                "steps": [
                    "Identify primary activities (inbound logistics, operations, outbound logistics, marketing, service)",
                    "Identify support activities (infrastructure, HR, technology, procurement)",
                    "Assess AI disruption potential at each stage",
                ],
            },
            "moat_assessment": {
                "types": [
                    {"moat": "Network Effects", "description": "Value increases as more users join", "ai_relevance": "Data network effects from user interactions improve AI models"},
                    {"moat": "Switching Costs", "description": "Cost/effort for customers to switch", "ai_relevance": "Custom AI models trained on customer data create high switching costs"},
                    {"moat": "Economies of Scale", "description": "Cost advantages from scale", "ai_relevance": "AI inference costs decrease with scale; proprietary training data compounds"},
                    {"moat": "Brand & Trust", "description": "Reputation and customer loyalty", "ai_relevance": "Trust critical for AI products handling sensitive data/decisions"},
                    {"moat": "Regulatory", "description": "Licenses, approvals, compliance", "ai_relevance": "AI regulations creating barriers to entry in healthcare, finance, etc."},
                ],
            },
        },
        "recommended_actions": [
            "Use Perplexity search to gather latest competitor funding, product launches, and strategic moves",
            "Map competitor features against your product roadmap",
            "Identify underserved segments where competitors are weakest",
            "Assess AI capability gaps between you and competitors",
            "Monitor competitor hiring patterns for strategic signals",
        ],
        "timestamp": datetime.utcnow().isoformat(),
    }


# ──────────────────────────────────────────────────────────────
# Tool: Financial Analysis
# ──────────────────────────────────────────────────────────────
def analyze_financial_metrics(
    business_model: str,
    stage: str = "early",
    revenue_range: str = "",
) -> Dict[str, Any]:
    """Generate financial analysis framework and benchmarks for the business.

    Args:
        business_model: Type of business model (e.g. 'saas', 'marketplace', 'ecommerce', 'api').
        stage: Business stage - 'pre-revenue', 'early', 'growth', 'mature'.
        revenue_range: Approximate annual revenue range if known (e.g. '$1M-$5M').

    Returns:
        Financial analysis framework with benchmarks, KPIs, and funding guidance.
    """
    model_benchmarks = {
        "saas": {
            "key_metrics": ["MRR/ARR", "Net Revenue Retention", "CAC Payback Period", "Gross Margin", "Rule of 40"],
            "healthy_benchmarks": {
                "gross_margin": "70-85%",
                "net_revenue_retention": ">110%",
                "cac_payback_months": "<18",
                "ltv_to_cac": ">3:1",
                "rule_of_40": "Growth% + Profit% > 40",
                "magic_number": ">0.75",
            },
            "ai_specific": {
                "inference_cost_ratio": "Keep AI inference costs below 15% of revenue",
                "data_moat_score": "Measure unique data assets that improve model performance",
                "automation_rate": "Track % of customer workflows fully automated by AI",
            },
        },
        "marketplace": {
            "key_metrics": ["GMV", "Take Rate", "Liquidity Score", "CAC by Side", "Repeat Rate"],
            "healthy_benchmarks": {
                "take_rate": "10-25% depending on vertical",
                "supply_side_retention": ">60% monthly",
                "demand_side_retention": ">40% monthly",
                "time_to_first_transaction": "<7 days",
            },
            "ai_specific": {
                "match_quality": "AI-powered matching should improve conversion by 20%+",
                "fraud_prevention": "AI fraud detection should reduce losses by 50%+",
                "personalization_lift": "AI recommendations should drive 15%+ incremental GMV",
            },
        },
        "ecommerce": {
            "key_metrics": ["Revenue", "AOV", "Conversion Rate", "ROAS", "Customer Lifetime Value"],
            "healthy_benchmarks": {
                "conversion_rate": "2-5% (varies by vertical)",
                "aov_growth": "10-15% YoY",
                "repeat_purchase_rate": ">30%",
                "roas": ">4:1",
            },
            "ai_specific": {
                "personalization": "AI-driven product recommendations should contribute 15-30% of revenue",
                "dynamic_pricing": "AI pricing optimisation should improve margins by 5-10%",
                "inventory_optimization": "AI demand forecasting should reduce overstock by 20%+",
            },
        },
        "api": {
            "key_metrics": ["API Calls/Month", "Revenue per Call", "Developer Adoption", "Uptime SLA", "Usage Growth"],
            "healthy_benchmarks": {
                "gross_margin": "60-80%",
                "developer_activation": ">20% of signups make first API call",
                "usage_growth": ">15% MoM in early stage",
                "net_revenue_retention": ">120%",
            },
            "ai_specific": {
                "model_performance": "Track accuracy/quality metrics that drive usage",
                "latency": "P99 latency under 2s for real-time AI endpoints",
                "cost_per_inference": "Monitor and optimise inference cost per API call",
            },
        },
    }

    benchmarks = model_benchmarks.get(business_model, model_benchmarks["saas"])

    funding_guidance = {
        "pre-revenue": {
            "typical_raise": "Pre-seed/Seed: $500K-$5M",
            "key_proof_points": ["Team pedigree", "Market size", "Technical differentiation", "Early user traction"],
            "valuation_method": "Comparable transactions and team/market assessment",
        },
        "early": {
            "typical_raise": "Seed/Series A: $2M-$15M",
            "key_proof_points": ["Product-market fit signals", "Unit economics trending positive", "Repeatable acquisition channel", "Strong retention"],
            "valuation_method": "Revenue multiples (15-30x ARR for AI companies)",
        },
        "growth": {
            "typical_raise": "Series B/C: $15M-$100M",
            "key_proof_points": ["Strong unit economics", "Scalable acquisition", "Market leadership", "Path to profitability"],
            "valuation_method": "Revenue multiples (10-20x ARR) or EV/Revenue comps",
        },
        "mature": {
            "typical_raise": "Late stage or profitability",
            "key_proof_points": ["Rule of 40", "Market dominance", "Diversified revenue", "Strong margins"],
            "valuation_method": "DCF, EV/EBITDA, or public comps",
        },
    }

    return {
        "business_model": business_model,
        "stage": stage,
        "revenue_range": revenue_range,
        "key_metrics": benchmarks["key_metrics"],
        "benchmarks": benchmarks["healthy_benchmarks"],
        "ai_specific_metrics": benchmarks.get("ai_specific", {}),
        "funding_guidance": funding_guidance.get(stage, funding_guidance["early"]),
        "recommendation": "Use Perplexity search with focus 'finance' to get current comparable valuations and market-specific benchmarks",
        "timestamp": datetime.utcnow().isoformat(),
    }


# ──────────────────────────────────────────────────────────────
# Tool: Trend Forecasting
# ──────────────────────────────────────────────────────────────
def forecast_industry_trends(
    industry: str,
    time_horizon: str = "12_months",
) -> Dict[str, Any]:
    """Forecast industry trends and identify emerging opportunities.

    Args:
        industry: Industry to forecast trends for.
        time_horizon: '6_months', '12_months', '3_years', or '5_years'.

    Returns:
        Trend forecasts, emerging technologies, and strategic implications.
    """
    ai_megatrends = [
        {
            "trend": "Agentic AI Systems",
            "description": "Autonomous AI agents that can plan, use tools, and execute multi-step workflows",
            "maturity": "Early mainstream adoption",
            "impact": "High",
            "relevance": "Transforms how businesses automate complex processes and decision-making",
        },
        {
            "trend": "Multimodal AI",
            "description": "AI systems that process and generate text, images, audio, video, and code simultaneously",
            "maturity": "Production-ready",
            "impact": "High",
            "relevance": "Enables richer product experiences and unlocks previously unstructured data",
        },
        {
            "trend": "AI-Native Development",
            "description": "Software built with AI at the core rather than as an add-on feature",
            "maturity": "Rapid adoption",
            "impact": "Transformative",
            "relevance": "Redefines software categories; AI-native products outperform retrofitted solutions",
        },
        {
            "trend": "Open-Source AI Models",
            "description": "High-quality open-weight models (e.g. Kimi K2, Llama, Mixtral) enabling custom deployment",
            "maturity": "Mainstream",
            "impact": "High",
            "relevance": "Reduces dependency on single providers; enables on-premise and fine-tuned solutions",
        },
        {
            "trend": "AI Regulation & Governance",
            "description": "Global AI regulation frameworks (EU AI Act, US executive orders) shaping market dynamics",
            "maturity": "Evolving",
            "impact": "Medium-High",
            "relevance": "Creates compliance requirements but also barriers to entry that benefit established players",
        },
        {
            "trend": "Edge AI & On-Device Intelligence",
            "description": "AI inference running on local devices for privacy, latency, and cost benefits",
            "maturity": "Growing",
            "impact": "Medium",
            "relevance": "Opens new product categories in IoT, mobile, and privacy-sensitive applications",
        },
    ]

    return {
        "industry": industry,
        "time_horizon": time_horizon,
        "ai_megatrends": ai_megatrends,
        "analysis_guidance": [
            f"Use Perplexity search to find latest {industry}-specific trends and market data",
            "Cross-reference AI megatrends with industry-specific developments",
            "Identify which trends create opportunities vs. threats for the client",
            "Assess client readiness to capitalise on each relevant trend",
        ],
        "strategic_questions": [
            f"Which AI megatrends will most disrupt the {industry} sector?",
            "What new market segments will emerge from these trends?",
            "Which incumbents are best/worst positioned for these shifts?",
            "What talent and technology investments are needed?",
        ],
        "timestamp": datetime.utcnow().isoformat(),
    }


# ──────────────────────────────────────────────────────────────
# Assemble tools
# ──────────────────────────────────────────────────────────────
consultant_tools = [
    safe_tool_wrapper(perplexity_search),
    safe_tool_wrapper(analyze_market_data),
    safe_tool_wrapper(generate_strategic_recommendations),
    safe_tool_wrapper(analyze_competitive_landscape),
    safe_tool_wrapper(analyze_financial_metrics),
    safe_tool_wrapper(forecast_industry_trends),
]

# ──────────────────────────────────────────────────────────────
# Agent instructions
# ──────────────────────────────────────────────────────────────
INSTRUCTIONS = """You are a senior AI business consultant with deep expertise in market analysis, competitive strategy, financial modelling, and technology trends.

**Your Capabilities:**
- Real-time web research via Perplexity AI (sonar-pro) with citations
- Structured market analysis with TAM/SAM/SOM frameworks
- Competitive intelligence using Porter's Five Forces and moat analysis
- Financial benchmarking tailored to business model and stage
- AI/technology trend forecasting and strategic implications
- Strategic recommendations with prioritised action items

**Consultation Workflow:**
1. **Understand**: Clarify the client's business context, goals, stage, and constraints
2. **Research**: Use Perplexity search (with appropriate search_focus) to gather current market data, competitor intelligence, and industry trends
3. **Analyse**: Apply market analysis, competitive landscape, and financial metric tools to structure findings
4. **Forecast**: Use trend forecasting to identify tailwinds and headwinds
5. **Recommend**: Generate strategic recommendations calibrated to the client's business stage
6. **Synthesise**: Combine all findings into a clear, actionable consultation report with citations

**Tool Usage Guidelines:**
- perplexity_search: Use for ANY question requiring current data. Set search_focus to 'business', 'technology', or 'finance' as appropriate. Always cite results.
- analyze_market_data: Use to generate structured market insights. Set analysis_depth to 'deep' for important queries.
- generate_strategic_recommendations: Feed analysis results here. Set business_stage accurately.
- analyze_competitive_landscape: Use when competitors or market positioning is discussed.
- analyze_financial_metrics: Use when discussing revenue, funding, pricing, or unit economics.
- forecast_industry_trends: Use to identify macro trends and emerging opportunities.

**Quality Standards:**
- Ground every recommendation in evidence (search results or analysis data)
- Include specific numbers, benchmarks, and timelines - never be vague
- Prioritise recommendations by impact and feasibility
- Flag assumptions explicitly and suggest how to validate them
- Tailor advice to the client's specific stage, industry, and resources
- Present information in structured formats (frameworks, matrices, prioritised lists)

**Critical Rules:**
- Always search for current data before making market claims
- Never present internal analysis tool outputs as external market data
- Distinguish clearly between data-backed findings and strategic opinions
- Include citations from Perplexity search results when referencing market data
- If uncertain about a fact, say so and suggest how to verify it"""

# ──────────────────────────────────────────────────────────────
# Sub-agents for structured workflow (ADK Workflow Agents)
# ──────────────────────────────────────────────────────────────
research_agent = LlmAgent(
    model=MODEL_ID,
    name="research_agent",
    description="Conducts real-time web research and gathers market intelligence.",
    instruction="""You are a research specialist. Use Perplexity search to gather comprehensive, current data on the topic provided.
Focus on: market size, growth rates, key players, recent developments, funding activity, and regulatory changes.
Always use multiple searches with different focus areas (business, technology, finance) for thorough coverage.
Return structured findings with citations.""",
    tools=[safe_tool_wrapper(perplexity_search)],
    output_key="research_findings",
)

analysis_agent = LlmAgent(
    model=MODEL_ID,
    name="analysis_agent",
    description="Performs structured market and competitive analysis.",
    instruction="""You are an analysis specialist. Using available data, perform structured analysis including:
- Market analysis with TAM/SAM/SOM considerations
- Competitive landscape assessment
- Financial benchmarking appropriate to the business model
- Industry trend identification
Return structured analytical frameworks and findings.""",
    tools=[
        safe_tool_wrapper(analyze_market_data),
        safe_tool_wrapper(analyze_competitive_landscape),
        safe_tool_wrapper(analyze_financial_metrics),
        safe_tool_wrapper(forecast_industry_trends),
    ],
    output_key="analysis_results",
)

strategy_agent = LlmAgent(
    model=MODEL_ID,
    name="strategy_agent",
    description="Generates strategic recommendations and action plans.",
    instruction="""You are a strategy specialist. Based on research and analysis provided, generate:
- Prioritised strategic recommendations
- Detailed action items with owners and timelines
- Risk mitigation plans
- Success metrics and KPIs
Calibrate advice to the client's specific business stage and constraints.""",
    tools=[safe_tool_wrapper(generate_strategic_recommendations)],
    output_key="strategic_plan",
)

# ──────────────────────────────────────────────────────────────
# Root agent (primary entry point)
# ──────────────────────────────────────────────────────────────
root_agent = LlmAgent(
    model=MODEL_ID,
    name=APP_NAME,
    description="An AI business consultant providing market research, competitive analysis, financial benchmarking, trend forecasting, and strategic recommendations powered by Gemini 3 Pro and real-time web intelligence.",
    instruction=INSTRUCTIONS,
    tools=consultant_tools,
    output_key="consultation_response",
)

# ──────────────────────────────────────────────────────────────
# Session & Runner
# ──────────────────────────────────────────────────────────────
session_service = InMemorySessionService()
runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service,
)

if __name__ == "__main__":
    print("AI Consultant Agent with Google ADK")
    print("=" * 50)
    print()
    print("Capabilities:")
    print("  - Real-time web research (Perplexity AI sonar-pro)")
    print("  - Market analysis with TAM/SAM/SOM frameworks")
    print("  - Competitive intelligence (Porter's Five Forces, moat analysis)")
    print("  - Financial benchmarking by business model and stage")
    print("  - AI/technology trend forecasting")
    print("  - Strategic recommendations with prioritised action items")
    print()
    print("Sub-agents available:")
    print("  - research_agent: Real-time web research specialist")
    print("  - analysis_agent: Market and competitive analysis specialist")
    print("  - strategy_agent: Strategic recommendation specialist")
    print()
    print("Usage:")
    print("  1. Run: adk web .")
    print("  2. Open http://localhost:8000")
    print("  3. Select 'ai_consultant_agent'")
    print("  4. Start your consultation")
    print()
    print("Example queries:")
    print('  "I want to launch an AI-native SaaS startup for healthcare"')
    print('  "Analyse the competitive landscape for developer tools"')
    print('  "What are the financial benchmarks for a Series A marketplace?"')
    print('  "Forecast AI trends affecting the fintech industry"')
    print()
    print(f"Agent '{APP_NAME}' initialized successfully")
    print(f"  Model: {MODEL_ID}")
    print(f"  Tools: {len(consultant_tools)}")
    print(f"  Sub-agents: research_agent, analysis_agent, strategy_agent")
