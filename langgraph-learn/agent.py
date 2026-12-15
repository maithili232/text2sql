# """
# A LangGraph example demonstrating cycles + Human-in-the-loop (HITL).

# Graph shape (cyclic):

#     __start__
#         |
#     classifier
#         |
#       router
#        / | \
#  logical poet therapist
#        \ | /
#     should_continue
#        /         \
#   classifier     __end__

# Key LangGraph concepts shown:
#   - interrupt()     : pauses the graph mid-node to wait for human input
#   - MemorySaver     : checkpointer that saves state so the graph can resume
#   - Command(resume) : resumes a paused graph with the human's response
#   - Cyclic edges    : agent nodes loop back to classifier instead of END

# Run:
#     pip install langgraph langchain-openai pydantic
#     export OPENAI_API_KEY=sk-...
#     python agent.py
# """

from dotenv import load_dotenv
load_dotenv(dotenv_path="../.env")

import uuid
from typing import TypedDict, Literal, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import MemorySaver
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# MOCK TOOL
# ---------------------------------------------------------------------------

@tool
def send_email(to: str, subject: str, body: str) -> str:
    """Send an email with the poem. (Mock — prints to console instead of sending.)"""
    print(f"\n[MOCK EMAIL]")
    print(f"To:      {to}")
    print(f"Subject: {subject}")
    print(f"Body:\n{body}")
    print(f"[Email sent successfully]\n")
    return f"Email sent to {to}"


# ---------------------------------------------------------------------------
# 1. STATE
# ---------------------------------------------------------------------------

class State(TypedDict):
    messages: Annotated[list, add_messages]
    message_type: str | None


# ---------------------------------------------------------------------------
# 2. LLM + STRUCTURED OUTPUT for the classifier
# ---------------------------------------------------------------------------

llm = ChatOpenAI(model="gpt-4o")


class MessageClassifier(BaseModel):
    message_type: Literal["emotional", "logical", "creative"] = Field(
        description=(
            "Classify the user's message. "
            "'creative' if they explicitly ask for a poem, song, or creative writing — even if the topic is emotional (e.g. loneliness, heartbreak). "
            "'emotional' if they are venting, seeking support, or discussing feelings WITHOUT asking for creative writing. "
            "'logical' if they want facts, analysis, or a direct answer."
        )
    )


# ---------------------------------------------------------------------------
# 3. NODES
# ---------------------------------------------------------------------------

def classifier_node(state: State) -> dict:
    """Classify the last user message."""
    last_message = state["messages"][-1]
    classifier_llm = llm.with_structured_output(MessageClassifier)
    result = classifier_llm.invoke([
        SystemMessage(content="Classify the user's message."),
        HumanMessage(content=last_message.content),
    ])
    return {"message_type": result.message_type}


def therapist_node(state: State) -> dict:
    """Warm, empathetic response — then pause for human input via interrupt()."""
    last_message = state["messages"][-1]
    reply = llm.invoke([
        SystemMessage(content=(
            "You are a compassionate therapist. Acknowledge the person's "
            "feelings, ask gentle questions, and avoid giving unsolicited "
            "advice. Keep responses to 2-4 sentences."
        )),
        HumanMessage(content=last_message.content),
    ])

    print(f"\nAssistant (therapist): {reply.content}\n")

    # interrupt() pauses the graph here and waits for human input.
    # Whatever the human types is returned as next_input when graph resumes.
    next_input = interrupt("Waiting for your response...")

    return {
        "messages": [
            {"role": "assistant", "content": reply.content},
            {"role": "user", "content": next_input},
        ]
    }


def logical_node(state: State) -> dict:
    """Direct, factual response — then pause for human input via interrupt()."""
    last_message = state["messages"][-1]
    reply = llm.invoke([
        SystemMessage(content=(
            "You are a precise, logical assistant. Give clear, factual, "
            "well-reasoned answers. No filler, no emotional language."
        )),
        HumanMessage(content=last_message.content),
    ])

    print(f"\nAssistant (logical): {reply.content}\n")

    next_input = interrupt("Waiting for your response...")

    return {
        "messages": [
            {"role": "assistant", "content": reply.content},
            {"role": "user", "content": next_input},
        ]
    }


def poet_node(state: State) -> dict:
    """Write a poem, offer to email it (with HITL approval), then continue."""
    last_message = state["messages"][-1]
    reply = llm.invoke([
        SystemMessage(content=(
            "You are a creative poet. Write a short, vivid poem on the topic "
            "the user mentions. Keep it under 10 lines."
        )),
        HumanMessage(content=last_message.content),
    ])

    print(f"\nAssistant (poet):\n{reply.content}\n")

    # interrupt() #1 — yes/no: does the user want to email this?
    email_choice = interrupt("Want to email this poem? (yes/no): ")

    if email_choice.strip().lower() in {"yes", "y"}:

        # interrupt() #2 — collect the email address
        email_address = interrupt("Enter email address: ")

        # interrupt() #3 — HITL approval gate before the tool executes
        approval = interrupt(f"Confirm: send poem to {email_address}? (yes/no): ")

        if approval.strip().lower() in {"yes", "y"}:
            # Tool only runs after human explicitly approves
            send_email.invoke({
                "to": email_address,
                "subject": "A Poem For You",
                "body": reply.content,
            })
        else:
            print("Email cancelled.\n")

    # interrupt() #4 — resume normal conversation loop
    next_input = interrupt("Anything else? ")

    return {
        "messages": [
            {"role": "assistant", "content": reply.content},
            {"role": "user", "content": next_input},
        ]
    }


# ---------------------------------------------------------------------------
# 4. ROUTER — routes after classifier
# ---------------------------------------------------------------------------

def router(state: State) -> Literal["therapist", "logical", "poet"]:
    if state.get("message_type") == "emotional":
        return "therapist"
    elif state.get("message_type") == "creative":
        return "poet"
    return "logical"


# ---------------------------------------------------------------------------
# 5. SHOULD CONTINUE — conditional edge after each agent node
#    Reads the latest user message (added by the node after interrupt resumes).
#    If the user wants to quit → END, otherwise loop back to classifier.
# ---------------------------------------------------------------------------

def should_continue(state: State) -> Literal["classifier", "__end__"]:
    last = state["messages"][-1]
    content = last.content if hasattr(last, "content") else last["content"]
    if content.strip().lower() in {"quit", "exit", "bye", "done", "thanks", "thank you"}:
        return END
    return "classifier"


# ---------------------------------------------------------------------------
# 6. BUILD THE GRAPH
# ---------------------------------------------------------------------------

graph_builder = StateGraph(State)

graph_builder.add_node("classifier", classifier_node)
graph_builder.add_node("therapist", therapist_node)
graph_builder.add_node("logical", logical_node)
graph_builder.add_node("poet", poet_node)

graph_builder.add_edge(START, "classifier")

graph_builder.add_conditional_edges(
    "classifier",
    router,
    {"therapist": "therapist", "logical": "logical", "poet": "poet"},
)

# Cyclic edges: after each agent, check should_continue
# instead of always going to END.
graph_builder.add_conditional_edges("therapist", should_continue)
graph_builder.add_conditional_edges("logical", should_continue)
graph_builder.add_conditional_edges("poet", should_continue)

# MemorySaver is the checkpointer — it saves the graph state after every step
# so that interrupt() can pause and the graph can resume from exactly where it left off.
memory = MemorySaver()
graph = graph_builder.compile(checkpointer=memory)


# ---------------------------------------------------------------------------
# 7. RUN IT
# ---------------------------------------------------------------------------

def run_chat():
    print("Chat started. Type 'quit' or 'bye' to end.\n")

    # thread_id lets the checkpointer track this specific conversation.
    # Multiple threads = multiple independent conversations in memory.
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    user_input = input("You: ").strip()

    # First invocation — starts the graph from scratch.
    graph.invoke(
        {"messages": [{"role": "user", "content": user_input}], "message_type": None},
        config=config,
    )

    while True:
        snapshot = graph.get_state(config)

        # Collect pending interrupts — must check this BEFORE snapshot.next,
        # because after a replay resume, snapshot.next can be empty even when
        # a subsequent interrupt is still pending.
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
    run_chat()
