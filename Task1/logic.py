
from operator import itemgetter

from schema import FinancialSummary, MarketNews,Router
from prompts import FINANCIAL_PROMPT,MARKET_PROMPT,ROUTE_PROMPT

from langchain_core.runnables import RunnableLambda
from langchain_core.runnables import RunnableParallel
from langchain_core.output_parsers import PydanticOutputParser

from langchain_groq import ChatGroq
from dotenv import load_dotenv

load_dotenv()


def fetch_structured_financials(query: str) -> str:
    return (
        "Financial Data DB Record: Company: FinCorp Inc. | Quarter: Q3 2025 | "
        "Total Revenue: $45.00 billion | Net Income: $3.20 billion | EPS: $1.25."
    )

def fetch_unstructured_news(query: str) -> str:
    return("News Wire Extract:\n"
        "1. FinCorp Shares Jump as Analysts Upgrade Price Target\n"
        "2. FinCorp's AI Integration Drives Strong Market Rally\n"
        "3. Investors Cheer FinCorp's Better-Than-Expected Quarter"
    )

class Logic:
    def __init__(self):
        self.llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)
        router_prompt = ROUTE_PROMPT.partial(
            format_instructions = self.router_parser().get_format_instructions()
        )
        self.router_chain = router_prompt|self.llm|self.router_parser()
# -----------------parser--------------
    def parse_financial_summary(self):
        parser = PydanticOutputParser(pydantic_object=FinancialSummary)
        return parser

    def parse_market_news(self):
        parser = PydanticOutputParser(pydantic_object=MarketNews)
        return parser

    def router_parser(self):
        parser = PydanticOutputParser(pydantic_object=Router)
        return parser   

#---------------------------Chain--------------------
    def handel_and_chain_financial_summary(self,query,financial_data):
        prompt = FINANCIAL_PROMPT.partial(
            format_instructions = self.parse_financial_summary().get_format_instructions()
        )
        chain = prompt|self.llm|self.parse_financial_summary()
        return chain.invoke({"query": query, "financial_data": financial_data})

    def handel_and_chain_market_news(self,query,news_data):
        prompt = MARKET_PROMPT.partial(
            format_instructions = self.parse_market_news().get_format_instructions()
        )
        chain = prompt|self.llm|self.parse_market_news()
        return chain.invoke({"query": query, "news_data": news_data})
#---------------------------Router---------------------------
    def route(self,output:dict):
        intent = output["intent"].type   
        query = output["query"]    
        if intent == "financial":
           return self.handel_and_chain_financial_summary(query, output["financial_data"])
        elif intent == "news":
            return self.handel_and_chain_market_news(query, output["news_data"])
        else:
           raise ValueError(f"Invalid route: {intent}")

    def build_router(self):
        return RunnableParallel(
        intent=self.router_chain,
        query=itemgetter("query"),
        financial_data=itemgetter("query") | RunnableLambda(fetch_structured_financials),
        news_data=itemgetter("query") | RunnableLambda(fetch_unstructured_news),
        )| RunnableLambda(self.route)