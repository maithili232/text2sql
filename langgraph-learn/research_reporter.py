"""
Parallel Research Reporter — LangGraph concepts covered:
  - Subgraphs   : ResearchAgent is its own compiled graph
  - Send API    : spawns ResearchAgents in parallel on different subtopics
  - Streaming   : WriterAgent streams the final report token by token
  - HITL        : approval gate before emailing the report
"""

from dotenv import load_dotenv
load_dotenv(dotenv_path="../.env")

import uuid
from typing import TypedDict, Literal, Annotated

# Graph building
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.types import interrupt, Command, Send
from langgraph.checkpoint.memory import MemorySaver

# LLM
from langchain_openai import ChatOpenAI

# Messages
from langchain_core.messages import HumanMessage, SystemMessage

# Tools
from langchain_core.tools import tool
from langchain_tavily import TavilySearch

# Pydantic
from pydantic import BaseModel, Field

import operator


# ---------------------------------------------------------------------------
# STATE
# ---------------------------------------------------------------------------

class MainState(TypedDict):
    topic: str                                              # user's research topic
    subtopics: list[str]                                    # split by supervisor
    research_results: Annotated[list[str], operator.add]   # accumulated from parallel agents
    final_report: str                                       # written by WriterAgent


class ResearchState(TypedDict):
    subtopic: str
    # Must match MainState field name so LangGraph merges results correctly via operator.add
    research_results: Annotated[list[str], operator.add]


# ---------------------------------------------------------------------------
# LLM
# ---------------------------------------------------------------------------

llm = ChatOpenAI(model="gpt-4o")
search_tool = TavilySearch(max_results=3)


class SubtopicSplitter(BaseModel):
    subtopics: list[str] = Field(
        description="List of 3 specific subtopics to research based on the main topic."
    )


# ---------------------------------------------------------------------------
# NODES
# ---------------------------------------------------------------------------

def supervisor_node(state: MainState) -> dict:
    """Split the main topic into 3 subtopics for parallel research."""
    splitter_llm = llm.with_structured_output(SubtopicSplitter)
    result = splitter_llm.invoke([
        SystemMessage(content="Split the given topic into exactly 3 specific subtopics to research."),
        HumanMessage(content=state["topic"]),
    ])
    print(f"\nSupervisor split '{state['topic']}' into:\n" + "\n".join(f"  - {s}" for s in result.subtopics) + "\n")
    return {"subtopics": result.subtopics}


# ---------------------------------------------------------------------------
# RESEARCH AGENT — subgraph
# ---------------------------------------------------------------------------
# A subgraph is a fully compiled graph used as a node inside the main graph.
# It has its own state (ResearchState), nodes, and edges.

def research_node(state: ResearchState) -> dict:
    """Search the web for a subtopic and summarize findings."""
    # Step 1: fetch real search results via Tavily
    search_results = search_tool.invoke(state["subtopic"])
    # TavilySearch returns either a list of strings or a list of dicts depending on version
    context = "\n\n".join(
        r if isinstance(r, str) else f"Source: {r.get('url', '')}\n{r.get('content', '')}"
        for r in search_results
    )

    # Step 2: LLM summarizes the search results
    reply = llm.invoke([
        SystemMessage(content=(
            "You are a research assistant. Summarize the following web search results "
            "into 3-5 concise, insightful sentences."
        )),
        HumanMessage(content=f"Subtopic: {state['subtopic']}\n\nSearch Results:\n{context}"),
    ])

    print(f"Researched: {state['subtopic']}")
    return {"research_results": [reply.content]}


# Build and compile the ResearchAgent as its own graph
research_builder = StateGraph(ResearchState)
research_builder.add_node("research", research_node)
research_builder.add_edge(START, "research")
research_builder.add_edge("research", END)

research_agent = research_builder.compile()  # this becomes a node in the main graph


# ---------------------------------------------------------------------------
# FAN-OUT NODE — Send API
# ---------------------------------------------------------------------------
# This is NOT a regular node that returns a state update.
# Instead it returns a list of Send() objects — one per subtopic.
# Each Send() tells LangGraph: "run this node with this input, in parallel."

def fan_out(state: MainState) -> list[Send]:
    return [
        Send("research_agent", {"subtopic": subtopic, "research_results": []})
        for subtopic in state["subtopics"]
    ]


# ---------------------------------------------------------------------------
# AGGREGATOR NODE
# ---------------------------------------------------------------------------
# By the time this runs, all 3 parallel research_agents have finished.
# Their results are already merged into state["research_results"] via operator.add.
# This node just formats them into a single string for the writer.

def aggregator_node(state: MainState) -> dict:
    combined = "\n\n".join(
        f"Subtopic {i+1} — {subtopic}:\n{result}"
        for i, (subtopic, result) in enumerate(zip(state["subtopics"], state["research_results"]))
    )
    print("\nAll research complete. Aggregating...\n")
    return {"final_report": combined}


# ---------------------------------------------------------------------------
# WRITER NODE — streaming
# ---------------------------------------------------------------------------
# Instead of llm.invoke() which waits for the full response,
# llm.stream() yields tokens one by one as they are generated.
# We print each token immediately so the user sees the report being written live.

def writer_node(state: MainState) -> dict:
    print("\n--- Final Report ---\n")

    full_report = ""

    for chunk in llm.stream([
        SystemMessage(content=(
            "You are a report writer. Given research findings on multiple subtopics, "
            "write a cohesive, well-structured report. Use clear headings for each subtopic."
        )),
        HumanMessage(content=state["final_report"]),
    ]):
        print(chunk.content, end="", flush=True)  # print each token as it arrives
        full_report += chunk.content

    print("\n")
    return {"final_report": full_report}


# ---------------------------------------------------------------------------
# EMAIL NODE — mock tool + HITL approval
# ---------------------------------------------------------------------------

@tool
def send_email(to: str, subject: str, body: str) -> str:
    """Mock email sender — prints to console instead of actually sending."""
    print(f"\n[MOCK EMAIL]")
    print(f"To:      {to}")
    print(f"Subject: {subject}")
    print(f"Body:\n{body}")
    print(f"[Email sent successfully]\n")
    return f"Email sent to {to}"


def email_node(state: MainState) -> dict:
    """HITL gate — ask for approval before emailing the report."""

    # interrupt() #1 — yes/no
    choice = interrupt("Want to email this report? (yes/no): ")

    if choice.strip().lower() in {"yes", "y"}:

        # interrupt() #2 — collect email address
        email_address = interrupt("Enter email address: ")

        # interrupt() #3 — approval gate before tool executes
        approval = interrupt(f"Confirm: send report to {email_address}? (yes/no): ")

        if approval.strip().lower() in {"yes", "y"}:
            send_email.invoke({
                "to": email_address,
                "subject": f"Research Report: {state['topic']}",
                "body": state["final_report"],
            })
        else:
            print("Email cancelled.\n")

    return {}


# ---------------------------------------------------------------------------
# BUILD THE MAIN GRAPH
# ---------------------------------------------------------------------------

main_builder = StateGraph(MainState)

# Add nodes
main_builder.add_node("supervisor", supervisor_node)
main_builder.add_node("research_agent", research_agent)   # subgraph as a node
main_builder.add_node("aggregator", aggregator_node)
main_builder.add_node("writer", writer_node)
main_builder.add_node("email", email_node)

# Edges
main_builder.add_edge(START, "supervisor")

# fan_out is a conditional edge — it returns Send() objects instead of a node name.
# LangGraph sees the list of Send() and spawns parallel executions.
main_builder.add_conditional_edges("supervisor", fan_out, ["research_agent"])

# Once all parallel research_agents finish, aggregator runs
main_builder.add_edge("research_agent", "aggregator")
main_builder.add_edge("aggregator", "writer")
main_builder.add_edge("writer", "email")
main_builder.add_edge("email", END)

memory = MemorySaver()
graph = main_builder.compile(checkpointer=memory)


# ---------------------------------------------------------------------------
# RUN
# ---------------------------------------------------------------------------

def run():
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    topic = input("Enter a research topic: ").strip()

    graph.invoke(
        {"topic": topic, "subtopics": [], "research_results": [], "final_report": ""},
        config=config,
    )

    while True:
        snapshot = graph.get_state(config)
        interrupts = [intr for task in snapshot.tasks for intr in task.interrupts]

        if interrupts:
            for intr in interrupts:
                print(intr.value)
            user_input = input("You: ").strip()
            graph.invoke(Command(resume=user_input), config=config)
        elif not snapshot.next:
            print("Done!")
            break


if __name__ == "__main__":
    run()
