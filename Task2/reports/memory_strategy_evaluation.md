# Executive RAG Agent: Memory Strategy & Architecture Evaluation
**Project:** Enterprise Executive Conversational Agent  
**Client/Stakeholder:** Priya & Executive Board, NexusAgent Systems  
**Engineer:** [Insert Name]  
**Date:** [Insert Date]  

---

## 1. Executive Summary

Our previous prototype bots hallucinated because they were stateless: every query was executed as a fresh LLM call, so follow-up questions such as "And what about the previous quarter?" lost their referent, and long sessions hit token limits that pushed crucial history out of the context.

The proposed system is a modular RAG pipeline built around a single conversational agent. The agent routes each natural language query to one or more tools: a SQL tool for structured sales and contract metrics (PostgreSQL), a VectorStoreQA tool for unstructured HR and operations guidelines, and a SERP API tool for live market news. It can combine several tools in one answer (for example, comparing internal revenue with current market events).

To fix the context loss, the agent uses a hybrid memory layer. `ConversationBufferWindowMemory` (k=5) preserves short-term conversational flow verbatim, while `VectorStoreRetrieverMemory` retrieves the top-K semantically relevant past exchanges from a vector store. Together they balance short-term flow with long-term recall while keeping the context window lean.

## 2. Architectural Diagram (Mermaid)

The full diagram is in `architecture/pipeline_diagram.md`. A summary version:

```mermaid
flowchart TD
    U["User (Executive)"] -->|Natural language query| A

    subgraph MEM["Memory Layer"]
        WM["ConversationBufferWindowMemory<br/>last K=5 turns"]
        SM["VectorStoreRetrieverMemory<br/>semantic recall (FAISS)"]
    end

    WM -->|chat_history| A
    SM -->|history| A

    A["Tool-Calling Agent<br/>(LLM + tool descriptions)"]

    A -->|Sales / contracts / employees| T1["EnterpriseSQLDB<br/>SQL chain"]
    A -->|HR / Ops policies| T2["VectorStoreQA<br/>RetrievalQA"]
    A -->|Live market news| T3["LiveMarketNews<br/>SerpAPIWrapper"]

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

**Routing:** the agent reads each tool's `description` and decides which tool (or combination) to call.  
**Memory injection:** the window memory is injected as chat messages (`chat_history`), and the semantic memory as text in the system message (`history`), before every LLM call. After each turn, the exchange is saved to both memories.

## 3. Memory Strategy Comparison (Buffer Window vs. VectorStoreRetrieverMemory)

| Criterion | `ConversationBufferWindowMemory` (k=5) | `VectorStoreRetrieverMemory` (top-K) |
|---|---|---|
| **What it returns** | The last K interactions, verbatim, in order | The K stored chunks most semantically similar to the current query |
| **Token consumption** | Bounded: at most K interactions. Cost depends on message length, and long answers (e.g. SQL results) can make 5 turns expensive | Bounded: at most K chunks regardless of session length |
| **Latency** | Negligible: in-memory list slice, no model call | Adds one embedding call for the query plus a vector search per turn. Small for FAISS, but non-zero |
| **Context loss** | High for older turns: anything beyond the last K interactions is dropped permanently | Low for older turns: any past exchange can be recalled if it is semantically related |
| **Weaknesses** | Forgets early context in long sessions | May return similar but irrelevant chunks, has no guaranteed chronological order, and handles short follow-ups ("and then?") poorly because they carry little meaning to search on |
| **Hallucination risk** | Model may guess when the needed fact has scrolled out of the window | Model may be misled by an irrelevant retrieved chunk |
| **Extra cost** | None | Embedding model and vector store (local in our setup) |

**Token consumption.** Both strategies cap the context, unlike a full buffer that grows with every turn. The window cap is by turn count, and the semantic cap is by chunk count. Neither is a hard token limit, so very long messages can still inflate the prompt.

**Latency.** The window memory is effectively free. The semantic memory adds an embedding and similarity search on each turn. With a local embedding model and an in-memory FAISS index this is small compared to the LLM and tool calls, which dominate total response time.

**Context loss and recall.** This is where the two differ most. The window keeps flow but forgets by recency. The semantic memory keeps relevance but loses order and short-reference resolution. Each covers the other's blind spot.

*Note: the figures above are qualitative. Measured token counts and latency per turn can be added by logging them during test sessions.*

## 4. Context Window & Token Optimization

**Recommendation: hybrid memory (Window k=5 + VectorStoreRetrieverMemory top-K=3).**

**Why the window (k=5) is the base layer.** Executives ask follow-up questions that depend on the immediately preceding turns ("And what about EMEA?", "What is the difference between them?"). These need exact wording and order, including exact numbers from the last answers. A window of 5 interactions is large enough to hold a typical analytical thread, and small enough to keep the prompt lean. Because it is verbatim, recent figures are never paraphrased or distorted.

**Why the semantic memory is added.** When a session grows beyond five turns, the window silently drops older context, which is exactly the failure mode that caused hallucinations in the prototypes. The semantic memory retrieves only the top-3 chunks relevant to the current question, so older facts can return to the prompt without the prompt growing with session length.

**How they integrate.** Each memory has its own key so they do not collide in `CombinedMemory`: `chat_history` (messages, from the window) and `history` (text, from the vector store). Both use the same `input` key. In the prompt, the semantic recall is placed in the system message as background reference ("use it only if relevant"), and the window is placed as the recent conversation. After each turn, `save_context` writes the exchange to both.

**Keeping it strictly accurate.**
- The system prompt tells the agent to use a tool for internal data and to say so when a tool does not contain the answer, instead of guessing.
- The agent is told to treat retrieved past context as optional background.
- Exact numbers always come from the SQL tool or from the verbatim window, never from a summary. This is why a summarizing memory (`ConversationSummaryMemory`) was not chosen: summarization can drop or alter figures and adds an extra LLM call per turn.
- `max_iterations=5` bounds the agent loop and its token usage.

**Limitation.** The current vector store is in-memory FAISS, so long-term memory lasts for one session only. For production, persist it with `save_local` or move to a persistent store such as pgvector, with a separate collection per user.

## 5. Tool Integration (SQL & External APIs)

All three are wrapped as LangChain `Tool` objects with a unique `name`, a `func` (takes a string and returns a string), and a `description` the agent uses for routing.

### 5.1 SQL Database Chain (`EnterpriseSQLDB`)
Maps natural language to structured enterprise metrics defined in `enterprise_schema.sql` (`regional_sales`, `client_contracts`, `employee_roster`), loaded into PostgreSQL.

1. `SQLDatabase` connects to PostgreSQL and provides the table schema (`get_table_info()`).
2. An LLM chain (`prompt | llm | parser`) translates the question plus schema into a PostgreSQL query.
3. The output is cleaned and a safety check rejects anything that is not a `SELECT`.
4. The query is executed and the raw rows are returned.
5. A second LLM chain turns the rows into a natural language answer.

**Safeguards.** The `SELECT`-only check blocks destructive statements. In production this should be combined with a read-only database user and `include_tables` to hide sensitive tables such as `employee_roster` (which holds clearance levels).

### 5.2 VectorStoreQA (`VectorStoreQA`)
Retrieves unstructured HR and operations guidelines (remote work, leave, expenses, security) from a vector store.

1. Guideline texts are embedded and stored in a FAISS vector store (a placeholder for the NexusAgent custom vector database).
2. At query time, the retriever embeds the question and returns the top-K most similar chunks.
3. An LLM answers using only that context, and is instructed to say so if the answer is not in it.

This is the retrieval-augmented generation step: answers are grounded in company documents rather than in the model's parametric memory, which reduces hallucination.

### 5.3 SERP API (`LiveMarketNews`)
`SerpAPIWrapper` is configured with the API key and search parameters (engine, language, country, number of results, news tab). The agent writes the search query, the wrapper returns readable text snippets, and the agent uses them in its answer. No extra LLM call is needed inside the tool because the output is already readable. This grounds answers about global market events in live data and prevents outdated answers from the model's training cutoff.

### 5.4 Agent orchestration
The agent is built with `create_tool_calling_agent` and run by an `AgentExecutor`. It follows the ReAct pattern (reason, call a tool, observe the result, repeat), implemented through native tool calling rather than text-based ReAct parsing, for better reliability with Groq-hosted models. It can call one tool, chain several (for example SQL then SERP for "compare our APAC revenue with market news"), or answer from memory without any tool.