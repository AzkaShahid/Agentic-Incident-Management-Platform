from app.knowledge_base import KnowledgeBase


def main():
    kb = KnowledgeBase()

    try:
        count = kb.index_runbooks()

        print(f"Indexed {count} runbooks")

        print("\n=== SEMANTIC SEARCH ===")

        query = (
            "Payment requests are failing because "
            "no database connections are available"
        )

        results = kb.search(query)

        for result in results:
            print(
                result.runbook.runbook_id,
                result.runbook.title,
                result.relevance_score,
            )

    finally:
        kb.close()


if __name__ == "__main__":
    main()