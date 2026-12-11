from logic import Logic
from schema import FinancialSummary, MarketNews


def show(result):
    """Print the result in a readable way based on its type."""
    if isinstance(result, FinancialSummary):
        print(f"\n📊 {result.company_name} | {result.quarter}")
        print(f"   Revenue:    ${result.total_revenue:,.2f} million")
        print(f"   Net income: ${result.net_income:,.2f} million\n")
    elif isinstance(result, MarketNews):
        print(f"\n📰 {result.company_name}")
        print(f"   Sentiment: {result.sentiment_score}")
        for i, headline in enumerate(result.top_headlines, 1):
            print(f"   {i}. {headline}")
        print()


def main():
    logic = Logic()
    router = logic.build_router()

    print("FinCorp chatbot (type 'exit' to quit)")
    while True:
        question = input("You: ").strip()
        if question.lower() in ("exit", "quit"):
            break
        if not question:
            continue
        try:
            result = router.invoke({"query": question})
            show(result)
        except Exception as e:
            print(f"❌ Error: {e}\n")


if __name__ == "__main__":
    main()