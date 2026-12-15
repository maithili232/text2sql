"""
Unity Learning Support Agent — built to accelerate learning during a game dev course.

Graph shape:
    __start__
        |
    classifier
    (conceptual / debugging / resources)
        |
        ├── concept_agent   : explains Unity concepts
        ├── debug_agent     : helps debug Unity errors
        └── resource_agent  : finds tutorials/docs + saves to resources.md (HITL)
              |
          should_continue
           /           \
      classifier        END

LangGraph concepts covered:
  - State, nodes, conditional edges
  - Structured output (classifier)
  - Cycles (should_continue loop)
  - HITL (confirm before saving a resource)
  - Tool calling (save_resource writes to resources.md)
"""

from dotenv import load_dotenv
load_dotenv(dotenv_path="../.env")

import uuid
from typing import TypedDict, Literal, Annotated

# Graph building
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import MemorySaver

# LLM
from langchain_openai import ChatOpenAI

# Messages
from langchain_core.messages import HumanMessage, SystemMessage

# Tools
from langchain_core.tools import tool

# Pydantic
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# STATE
# ---------------------------------------------------------------------------

class State(TypedDict):
    messages: Annotated[list, add_messages]  # full conversation history
    query_type: str | None                   # set by classifier, read by router


# ---------------------------------------------------------------------------
# LLM + CLASSIFIER
# ---------------------------------------------------------------------------

llm = ChatOpenAI(model="gpt-4o")


class QueryClassifier(BaseModel):
    query_type: Literal["conceptual", "debugging", "resources"] = Field(
        description=(
            "'conceptual' if the user wants to understand a Unity concept "
            "(e.g. GameObjects, physics, scripting, animations). "
            "'debugging' if they have an error, bug, or broken code. "
            "'resources' if they want tutorials, docs, assets, or learning material."
        )
    )


# ---------------------------------------------------------------------------
# TOOL — save resource to resources.md
# ---------------------------------------------------------------------------

@tool
def save_resource(title: str, url: str, notes: str) -> str:
    """Save a Unity learning resource to resources.md."""
    with open("resources.md", "a") as f:
        f.write(f"\n## {title}\n")
        f.write(f"- **Link:** {url}\n")
        f.write(f"- **Notes:** {notes}\n")
    return f"Saved '{title}' to resources.md"


# ---------------------------------------------------------------------------
# NODES
# ---------------------------------------------------------------------------

def classifier_node(state: State) -> dict:
    """Classify the user's query into conceptual / debugging / resources."""
    last_message = state["messages"][-1]
    classifier_llm = llm.with_structured_output(QueryClassifier)
    result = classifier_llm.invoke([
        SystemMessage(content="Classify the user's Unity-related query."),
        HumanMessage(content=last_message.content),
    ])
    return {"query_type": result.query_type}


def concept_agent(state: State) -> dict:
    """Explain a Unity concept clearly."""
    last_message = state["messages"][-1]
    reply = llm.invoke([
        SystemMessage(content=(
            "You are a Unity expert and patient teacher. Explain Unity concepts "
            "clearly with simple analogies and short code examples where helpful. "
            "Keep responses focused and under 200 words."
        )),
        HumanMessage(content=last_message.content),
    ])
    print(f"\nAssistant (concept): {reply.content}\n")
    next_input = interrupt("Any follow-up questions? ")
    return {
        "messages": [
            {"role": "assistant", "content": reply.content},
            {"role": "user", "content": next_input},
        ]
    }


def debug_agent(state: State) -> dict:
    """Help debug a Unity error or code issue."""
    last_message = state["messages"][-1]
    reply = llm.invoke([
        SystemMessage(content=(
            "You are a Unity debugging expert. Diagnose the issue, explain why it "
            "happens, and provide a clear fix with corrected code. Be concise and precise."
        )),
        HumanMessage(content=last_message.content),
    ])
    print(f"\nAssistant (debug): {reply.content}\n")
    next_input = interrupt("Did that fix it? Any follow-up? ")
    return {
        "messages": [
            {"role": "assistant", "content": reply.content},
            {"role": "user", "content": next_input},
        ]
    }


def resource_agent(state: State) -> dict:
    """Suggest Unity learning resources and offer to save them."""
    last_message = state["messages"][-1]
    reply = llm.invoke([
        SystemMessage(content=(
            "You are a Unity learning guide. Suggest 2-3 high quality tutorials, "
            "docs, or assets for the user's topic. Include the title, URL, and a "
            "one-line description for each."
        )),
        HumanMessage(content=last_message.content),
    ])
    print(f"\nAssistant (resources):\n{reply.content}\n")

    # HITL: ask if user wants to save a resource
    save_choice = interrupt("Want to save any of these to resources.md? (yes/no): ")

    if save_choice.strip().lower() in {"yes", "y"}:
        title = interrupt("Resource title: ")
        url = interrupt("Resource URL: ")
        notes = interrupt("Any notes? ")

        # approval gate before writing to file
        approval = interrupt(f"Save '{title}' to resources.md? (yes/no): ")

        if approval.strip().lower() in {"yes", "y"}:
            result = save_resource.invoke({"title": title, "url": url, "notes": notes})
            print(f"\n{result}\n")
        else:
            print("Save cancelled.\n")

    next_input = interrupt("Anything else? ")
    return {
        "messages": [
            {"role": "assistant", "content": reply.content},
            {"role": "user", "content": next_input},
        ]
    }


# ---------------------------------------------------------------------------
# ROUTER + SHOULD CONTINUE
# ---------------------------------------------------------------------------

def router(state: State) -> Literal["concept_agent", "debug_agent", "resource_agent"]:
    if state.get("query_type") == "conceptual":
        return "concept_agent"
    elif state.get("query_type") == "debugging":
        return "debug_agent"
    return "resource_agent"


def should_continue(state: State) -> Literal["classifier", "__end__"]:
    last = state["messages"][-1]
    content = last.content if hasattr(last, "content") else last["content"]
    if content.strip().lower() in {"quit", "exit", "bye", "done", "thanks", "thank you"}:
        return END
    return "classifier"


# ---------------------------------------------------------------------------
# BUILD THE GRAPH
# ---------------------------------------------------------------------------

graph_builder = StateGraph(State)

graph_builder.add_node("classifier", classifier_node)
graph_builder.add_node("concept_agent", concept_agent)
graph_builder.add_node("debug_agent", debug_agent)
graph_builder.add_node("resource_agent", resource_agent)

graph_builder.add_edge(START, "classifier")
graph_builder.add_conditional_edges(
    "classifier",
    router,
    {"concept_agent": "concept_agent", "debug_agent": "debug_agent", "resource_agent": "resource_agent"},
)
graph_builder.add_conditional_edges("concept_agent", should_continue)
graph_builder.add_conditional_edges("debug_agent", should_continue)
graph_builder.add_conditional_edges("resource_agent", should_continue)

memory = MemorySaver()
graph = graph_builder.compile(checkpointer=memory)


# ---------------------------------------------------------------------------
# RUN
# ---------------------------------------------------------------------------

def run():
    print("Unity Support Agent — type 'quit' or 'bye' to exit.\n")
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    user_input = input("You: ").strip()
    graph.invoke(
        {"messages": [{"role": "user", "content": user_input}], "query_type": None},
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
            print("Goodbye!")
            break


if __name__ == "__main__":
    run()
