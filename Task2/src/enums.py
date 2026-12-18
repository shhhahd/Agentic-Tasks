

from enum import Enum



class ToolName(Enum):
    SQL_DB = "EnterpriseSQLDB"
    WIKI_QA = "VectorStoreQA"
    LIVE_MARKET_NEWS = "LiveMarketNews"


class MemoryKey(str, Enum):
    SEMANTIC_HISTORY = "history"
    CHAT_HISTORY = "chat_history"
    USER_INPUT = "input"