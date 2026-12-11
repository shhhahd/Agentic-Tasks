
from typing import List,Literal
from pydantic import BaseModel, Field

class FinancialSummary(BaseModel):
    company_name: str= Field(description="The official ticker or registered name of the entity (e.g., FinCorp Inc, AAPL)")
    quarter: str = Field(pattern=r"^Q[1-4] \d{4}$", description="Fiscal quarter in 'QX YYYY' format, e.g. 'Q3 2023'")
    total_revenue:float = Field(description="The total consolidated revenue reported for the specified quarter, represented as a numeric float in millions (e.g., `12450.50`)")
    net_income: float = Field(description="The bottom-line net income reported for the specified quarter, represented as a numeric float in millions (e.g., `3120.75`)")


class MarketNews(BaseModel):
    company_name:str=Field(description="The target company being analyzed in the news aggregator.")
    sentiment_score : float = Field(description="A calculated sentiment score derived from the aggregated news",ge=-1.0,le=1.0)
    top_headlines : List[str] = Field(description="A list containing exactly the top 3 most relevant news headlines impacting the company's market perception")


class Router(BaseModel):
    type: Literal["financial","news"]
    