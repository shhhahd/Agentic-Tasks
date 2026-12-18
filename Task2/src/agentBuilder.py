from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

SYSTEM_MESSAGE = (
    "You are the NexusAgent executive assistant. All questions are about "
    "NexusAgent Systems unless they explicitly ask about external news. "
    "Never ask which company is meant. "
    "You MUST use a tool for any question about sales, revenue, regions, "
    "contracts, employees, or company policies. "
    "If a tool does not contain the answer, say so; do not guess.\n\n"
    "Relevant past context:\n{history}"
)


class AgentBuilder:

    def __init__(self, llm, tools, memory, verbose: bool = True):
        self.llm = llm
        self.tools = tools
        self.memory = memory
        self.verbose = verbose

    def build(self) -> AgentExecutor:
        prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_MESSAGE),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])

        agent = create_tool_calling_agent(self.llm, self.tools, prompt)

        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            memory=self.memory,
            verbose=self.verbose,
            handle_parsing_errors=True,
            max_iterations=5,
        )