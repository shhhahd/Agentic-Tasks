from langchain_core.prompts import PromptTemplate

ROUTE_PROMPT = PromptTemplate.from_template(
    "You are a query router for FinCorp's financial analytics pipeline.\n"
    "Classify the user's query into exactly ONE route:\n\n"
    "1. 'financial': the user asks for hard numbers from earnings reports or the "
    "financial database (revenue, net income, quarterly results, earnings, profit).\n"
    "2. 'news': the user asks about market perception, sentiment, headlines, "
    "analyst opinions, recent events, or media coverage.\n\n"
    "Rules:\n"
    "- Decide based on the PRIMARY intent of the query.\n"
    "- If the query asks about reported figures, choose 'financial', even if it mentions the news.\n"
    "- If the query asks how the market feels or what is being said, choose 'news'.\n\n"
    "User query: {query}\n\n"
    "{format_instructions}"
)

FINANCIAL_PROMPT = PromptTemplate.from_template(
    "You are a precise financial data extraction engine for FinCorp. Extract the "
    "requested quarterly financial figures from the provided data.\n\n"
    "Strict rules:\n"
    "- Use ONLY the information in the data. Never estimate or invent numbers.\n"
    "- company_name: official registered name or ticker, exactly as it appears.\n"
    "- quarter: format 'QX YYYY' (e.g., 'Q3 2023').\n"
    "- total_revenue and net_income: plain floats in MILLIONS of USD "
    "('$12.45 billion' becomes 12450.0). No symbols, no commas, no text.\n"
    "- Net income can be negative for a loss.\n"
    "- Do not confuse consolidated revenue with segment revenue, or net income with operating income.\n\n"
    "Financial data:\n{financial_data}\n\n"
    "User query: {query}\n\n"
    "{format_instructions}"
)

MARKET_PROMPT = PromptTemplate.from_template(
    "You are a market sentiment analyst for FinCorp. Analyze the provided news "
    "and produce a clean sentiment overview.\n\n"
    "Strict rules:\n"
    "- company_name: the company the user asked about.\n"
    "- sentiment_score: float from -1.0 (highly negative) to 1.0 (highly positive), "
    "0.0 is neutral, rounded to 2 decimals.\n"
    "- top_headlines: EXACTLY 3 headlines, taken verbatim from the news. "
    "Never write or modify a headline.\n"
    "- Use ONLY the provided news. No outside knowledge.\n\n"
    "News articles:\n{news_data}\n\n"
    "User query: {query}\n\n"
    "{format_instructions}"
)