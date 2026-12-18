# NexusAgent - Modular RAG Pipeline

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart TD
    U["User (Executive)"] -->|Natural language query| A

    subgraph MEM["Memory Layer (CombinedMemory)"]
        WM["ConversationBufferWindowMemory<br/>last K=5 turns"]
        SM["VectorStoreRetrieverMemory<br/>semantic recall (FAISS)"]
    end

    WM -->|chat_history| A
    SM -->|chat_history| A

    A["Conversational ReAct Agent<br/>(LLM + tool descriptions)"]

    A -->|Sales / financial metrics| T1["Tool: EnterpriseSQLDB<br/>SQLDatabaseChain"]
    A -->|HR / Ops policies| T2["Tool: HR_Ops_Wiki<br/>RetrievalQA"]
    A -->|Live market news| T3["Tool: LiveMarketNews<br/>SerpAPIWrapper"]

    T1 --> DB[("PostgreSQL<br/>enterprise_metrics")]
    T2 --> VS[("Wiki Vector Store<br/>FAISS")]
    T3 --> WEB["SERP API<br/>Live web"]

    DB -->|Query results| A
    VS -->|Relevant chunks| A
    WEB -->|News snippets| A

    A -->|Final answer| R["Response to User"]
    A -.->|save_context| WM
    A -.->|save_context| SM
```