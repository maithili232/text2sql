"""
LangSmith Evaluation for the Research Reporter agent.

What we evaluate:
  1. report_relevance   — is the final report relevant to the input topic?
  2. subtopic_coverage  — does the report cover multiple distinct subtopics?
  3. report_coherence   — is the report well-structured and readable?

Run:
    python eval_research_reporter.py
"""

from dotenv import load_dotenv
load_dotenv(dotenv_path="../.env")

import uuid
from langsmith import Client
from langsmith.evaluation import evaluate
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

# Import the compiled graph from research_reporter
from research_reporter import graph
from langgraph.types import Command


# ---------------------------------------------------------------------------
# 1. DATASET — created manually on LangSmith platform
# ---------------------------------------------------------------------------

client = Client()
DATASET_NAME = "Research Reporter Eval Dataset"


# ---------------------------------------------------------------------------
# 2. TARGET FUNCTION
# Runs the graph on a topic and returns the final report.
# Auto-declines the email HITL interrupt so evals run fully automated.
# ---------------------------------------------------------------------------

def run_research_reporter(inputs: dict) -> dict:
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    topic = inputs.get("topic") or inputs.get("input", {}).get("topic", "")

    graph.invoke(
        {"topic": topic, "subtopics": [], "research_results": [], "final_report": ""},
        config=config,
    )

    # Auto-handle HITL interrupts — decline email so eval runs unattended
    while True:
        snapshot = graph.get_state(config)
        interrupts = [intr for task in snapshot.tasks for intr in task.interrupts]
        if interrupts:
            graph.invoke(Command(resume="no"), config=config)
        elif not snapshot.next:
            break

    final_state = graph.get_state(config)
    return {
        "final_report": final_state.values.get("final_report", ""),
        "subtopics": final_state.values.get("subtopics", []),
        "topic": topic,
    }


# ---------------------------------------------------------------------------
# 3. EVALUATORS — LLM-as-judge
# Each evaluator takes (run, example) and returns a score between 0 and 1.
# ---------------------------------------------------------------------------

evaluator_llm = ChatOpenAI(model="gpt-4o")


def report_relevance(run, example):
    """Is the final report relevant to the input topic?"""
    # Handle both flat {"topic": ...} and nested {"input": {"topic": ...}} formats
    topic = example.inputs.get("topic") or example.inputs.get("input", {}).get("topic", "")
    report = run.outputs.get("final_report", "")

    response = evaluator_llm.invoke([
        SystemMessage(content=(
            "You are an evaluator. Given a topic and a report, score 1 if the report "
            "is clearly relevant to the topic, 0 if it is off-topic or irrelevant. "
            "Reply with just 0 or 1."
        )),
        HumanMessage(content=f"Topic: {topic}\n\nReport:\n{report}"),
    ])
    score = 1 if "1" in response.content.strip() else 0
    return {"key": "report_relevance", "score": score}


def subtopic_coverage(run, example):
    """Does the report cover multiple distinct subtopics with clear sections?"""
    report = run.outputs.get("final_report", "")
    subtopics = run.outputs.get("subtopics", [])

    response = evaluator_llm.invoke([
        SystemMessage(content=(
            "You are an evaluator. Given a list of subtopics and a report, score 1 if "
            "the report has clear sections that cover each subtopic, 0 if subtopics are "
            "missing or blended together without structure. Reply with just 0 or 1."
        )),
        HumanMessage(content=f"Subtopics: {subtopics}\n\nReport:\n{report}"),
    ])
    score = 1 if "1" in response.content.strip() else 0
    return {"key": "subtopic_coverage", "score": score}


def report_coherence(run, example):
    """Is the report well-written, coherent, and readable?"""
    report = run.outputs.get("final_report", "")

    response = evaluator_llm.invoke([
        SystemMessage(content=(
            "You are an evaluator. Score 1 if the report is well-written, flows logically, "
            "and is easy to read. Score 0 if it is disjointed, repetitive, or hard to follow. "
            "Reply with just 0 or 1."
        )),
        HumanMessage(content=f"Report:\n{report}"),
    ])
    score = 1 if "1" in response.content.strip() else 0
    return {"key": "report_coherence", "score": score}


# ---------------------------------------------------------------------------
# 4. RUN EVALUATION
# ---------------------------------------------------------------------------

print("Running evaluation...\n")

results = evaluate(
    run_research_reporter,
    data=DATASET_NAME,
    evaluators=[report_relevance, subtopic_coverage, report_coherence],
    experiment_prefix="research-reporter",
    metadata={"model": "gpt-4o", "search": "tavily"},
)

print("\nEvaluation complete. View results at https://smith.langchain.com")
