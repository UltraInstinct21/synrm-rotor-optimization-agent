"""motor-deepagent launcher — creates a Deep Agents instance with Motor-CAD tools."""

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env", override=False)

from src.agent.factory import build_agent

if __name__ == "__main__":
    import sys

    agent, tools = build_agent()

    if len(sys.argv) > 1:
        from src.agent.tracing import invocation_metadata, invocation_tags, tracing_context

        query = " ".join(sys.argv[1:])
        config = {
            "configurable": {"thread_id": "run-py"},
            "tags": invocation_tags(["run.py"]),
            "metadata": invocation_metadata("run-py"),
            "run_name": "motor-deepagent:run-py",
        }
        with tracing_context(tags=invocation_tags(["run.py"]), metadata=invocation_metadata("run-py")):
            result = agent.invoke({"messages": [("user", query)]}, config=config)
        print(result["messages"][-1].content)
    else:
        print("motor-deepagent ready. Usage: python run.py 'your question'")
        print("Tools loaded:", len(tools))
