from langchain.memory import CombinedMemory
from langchain_groq import ChatGroq

from agentBuilder import AgentBuilder
from config import get_settings
from memoryManager import MemoryManager
from tools import Tools
from wiki_data import HR_OPS_TEXTS

def main():
    settings = get_settings()


    llm = ChatGroq(
        model=settings.llm_model,
        temperature=settings.llm_temperature,
        api_key=settings.llm_api_key.get_secret_value()
    )

    memory_manager  = MemoryManager()
    memory =CombinedMemory(
        memories=[
            memory_manager.get_semantic_memory(top_k=3)
            ,memory_manager.get_window_memory(top_k=5)

        ]
    )

    tools = Tools(
        llm=llm,
        wiki_texts=HR_OPS_TEXTS,
        embeddings=memory_manager.embedding_model,
        wiki_top_k=3,
    )

    tool_list = [
        tools.get_serp_tool(),
        tools.get_sql_tool(),
        tools.get_wiki_tool()
    ]


    agent = AgentBuilder(
        llm=llm, tools=tool_list, memory=memory
    ).build()


     # --- Chat loop ---
    print("NexusAgent Executive Assistant is ready. Type 'exit' to quit.")
    while True:
        query = input("\nYou: ").strip()
        if query.lower() in {"exit", "quit"}:
            break
        if not query:
            continue

        try:
            result = agent.invoke({"input": query})
            print(f"\nAgent: {result['output']}")
        except Exception as e:
            print(f"\nAgent error: {e}")


if __name__ == "__main__":
    main()