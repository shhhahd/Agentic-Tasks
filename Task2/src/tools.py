
from config import get_settings
from langchain_community.utilities import SerpAPIWrapper
from langchain_community.utilities import SQLDatabase


from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from enums import ToolName
from langchain.agents import Tool
from functools import partial
from langchain_community.vectorstores import FAISS





class Tools:

    def __init__(self,llm,embeddings, wiki_texts: list[str], wiki_top_k: int = 3):
        self.settings = get_settings()
        self.llm=llm

        self.db = SQLDatabase.from_uri(self.settings.db_url.get_secret_value())

        self.sql_chain = ChatPromptTemplate.from_template(
            "Write a PostgreSQL query for this question. "
            "Output only SQL, no markdown.\n"
            "Schema:\n{schema}\n"
            "Question: {question}\nSQL:"
        ) | llm | StrOutputParser()

        self.answer_chain = ChatPromptTemplate.from_template(
                "Answer the question using only this context.\n"
                "If the answer is not in the context, say so.\n"
                "Context:\n{context}\n\nQuestion: {question}\nAnswer:"
            )| llm | StrOutputParser()

        self.wiki_store = FAISS.from_texts(texts=wiki_texts, embedding=embeddings)
        self.wiki_retriever = self.wiki_store.as_retriever(
            search_kwargs={"k": wiki_top_k}
        )

    #----------------SQL TOOL-------------------------------
    def run_sql(self,question):
    # 1) Fetch the DB schema and let the LLM translate the question into a PostgreSQL query        
        sql = self.sql_chain.invoke(
            {"schema": self.db.get_table_info(),
             "question": question}
        )
        # 2) Clean the output (strip markdown code fences)
        sql = sql.replace("```sql", "").replace("```", "").strip()
        # 3) Safety check: reject anything that is not a SELECT query
        if not sql.lower().startswith("select"):
            return "Only SELECT queries are allowed."
        # 4) Execute the query against PostgreSQL
        rows = self.db.run(sql)
        # 5) Let the LLM turn the raw rows into a natural language answer
        return self.answer_chain.invoke(
            {"context": f"SQL: {sql}\nResult: {rows}", "question": question}
        )

    def get_sql_tool(self):
        return Tool(
            name=ToolName.SQL_DB.value,
            func=self.run_sql,
            description=("ALWAYS use this for any question about NexusAgent's internal data: "
            "regional sales and revenue (regions: North America, EMEA, APAC, LATAM, Nordics, Oceania; "
             "Q1 and Q2 revenue, target margin), client contracts (client name, value, status), "
            "and the employee roster (department, role, clearance). "
             "Input: the full question in natural language.")
        )


    #---------------------SERP TOOL-------------------------------------
    
    def get_serp_tool(self):
        serp= SerpAPIWrapper(
            serpapi_api_key = self.settings.serp_api.get_secret_value()
        )
        return Tool(
            name=ToolName.LIVE_MARKET_NEWS.value,
            func=serp.run,
            description=(
             "Use ONLY for live external news and market events outside the company "
             "(oil prices, stock market, economy). Never for internal company data."
                )
        )

# ---------------- WIKI TOOL ----------------
    def run_wiki(self, question: str) -> str:
        # 1) Retrieve the top-K most semantically similar chunks from the FAISS store
        docs = self.wiki_retriever.invoke(question)
        # 2) Join the chunks into a single context string
        context = "\n\n".join(d.page_content for d in docs)
        # 3) Let the LLM answer using only that context (say so if the answer is not in it)
        return self.answer_chain.invoke({"context": context, "question": question})

    def get_wiki_tool(self) -> Tool:
        return Tool(
            name=ToolName.WIKI_QA.value,
            func=self.run_wiki,
            description=("ALWAYS use this for NexusAgent's internal HR and operations policies: "
            "remote work, leave, sick days, working hours, expenses, travel, performance reviews, IT security."
            )
        )