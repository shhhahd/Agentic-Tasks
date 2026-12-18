from langchain.memory import ConversationBufferWindowMemory
from langchain.memory import VectorStoreRetrieverMemory

from langchain_community.vectorstores import FAISS

from langchain_huggingface import HuggingFaceEmbeddings

from config import get_settings
from enums import MemoryKey


class MemoryManager:

    def __init__(self):

        self.settings = get_settings()
        self.embedding_model = HuggingFaceEmbeddings(
        model_name=self.settings.embedding_model
)
        self.vector_store = FAISS.from_texts(
            texts=["NexusAgent Systems was founded to revolutionize enterprise data retrieval."],
            embedding=self.embedding_model,
        )
        

    def get_semantic_memory(self,return_messages:bool=False,top_k:int=5):
        retriever = self.vector_store.as_retriever(
                   search_kwargs={"k": top_k}
               )
        
        memory = VectorStoreRetrieverMemory(
            retriever=retriever,
            memory_key=MemoryKey.SEMANTIC_HISTORY.value,  # Will be used as {history} in prompt
            input_key=MemoryKey.USER_INPUT.value,  # The current user message
            return_messages=return_messages,
        )
        return memory

    def get_window_memory(self,return_messages:bool=True,top_k:int=5):
        memory = ConversationBufferWindowMemory(
            memory_key=MemoryKey.CHAT_HISTORY.value,
            input_key=MemoryKey.USER_INPUT.value,
            k=top_k,
            return_messages=return_messages
        )
        return memory

    def debug_print_chunks(self):
        print("\nAll retrievable memory chunks (vectorstore):\n")
        for doc in self.vector_store.docstore._dict.values():
          print("-", doc.page_content)