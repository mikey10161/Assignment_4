"""
Baseline Email Assistant, Part 8:
Five-category email triage and main agent.
"""

import os
import warnings
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from pydantic import BaseModel, Field

from prompts import agent_system_prompt, triage_system_prompt, triage_user_prompt

# --- Load API tokens ---

_ = load_dotenv(Path(__file__).with_name(".env"))

if not os.environ.get("OPENAI_API_KEY"):
    raise SystemExit("OPENAI_API_KEY is not set in the .env file.")

# --- Setup Profile ---

profile = {
    "name": "John",
    "full_name": "John Doe",
    "user_profile_background": "Student enrolled in DSC 565 - Building Generative AI Applications",
}

prompt_instructions = {
    "agent_instructions": "Use these tools when appropriate to help manage John's tasks efficiently."
}

# --- Example emails ---
# Format: (subject, email body, expected classification)

emails = [
    # LOWEST
    ("AI Writing Software", "Get 50% off our premium AI writing software. Subscribe today!", "lowest"),
    ("Prompt Engineering Course", "Purchase our prompt engineering certification course for $299.", "lowest"),
    ("AI Toolkit", "Buy our generative AI toolkit and access hundreds of AI applications.", "lowest"),
    ("LLM Hosting", "Sign up today for discounted LLM hosting subscriptions.", "lowest"),
    ("AI Certification", "Purchase our generative AI certification package for $199.", "lowest"),

    # LOW
    ("AI Newsletter", "Here is this week's newsletter covering developments in generative AI.", "low"),
    ("Guest Speaker", "An optional DSC 565 guest lecture will take place next Thursday.", "low"),
    ("RAG Resources", "Additional optional readings about RAG have been uploaded.", "low"),
    ("AI Research", "The department has published a new paper on LLM evaluation.", "low"),
    ("Lecture Recording", "The recording of our AI agents lecture is now available.", "low"),

    # MEDIUM
    ("Prompt Engineering Question", "Could you explain few-shot prompting from last week's reading? No rush.", "medium"),
    ("Project Ideas", "Could you send me ideas for our AI project? The proposal is due in three weeks.", "medium"),
    ("Group Meeting", "Can we arrange a meeting next week to discuss our future group project?", "medium"),
    ("Assignment Feedback", "Please review my feedback on your prompt design and respond within two weeks.", "medium"),
    ("Vector Database", "When you have time, could you explain your vector database implementation?", "medium"),

    # HIGH
    ("RAG Pipeline", "Please send your RAG pipeline code tonight before tomorrow's project check-in.", "high"),
    ("Assignment Deadline", "Your LangGraph assignment must be submitted by 11:59 PM tonight.", "high"),
    ("Debugging Help", "Please help debug our AI application this afternoon. We present tomorrow.", "high"),
    ("Presentation Slides", "Please finish your LLM evaluation slides by this evening.", "high"),
    ("Missing Documentation", "Your agent documentation is missing. Please upload it within 24 hours.", "high"),

    # HIGHEST
    ("Exposed API Key", "Your OpenAI API key is exposed on GitHub. Revoke it immediately.", "highest"),
    ("Compromised Credentials", "Unauthorized access has been detected. Disable your AI application credentials immediately.", "highest"),
    ("Unexpected API Charges", "Our AI agent is stuck in an infinite loop of paid API calls. Shut it down immediately.", "highest"),
    ("Submission Failure", "Our final project submission failed and the deadline is in 10 minutes. Upload the backup now.", "highest"),
    ("Data Exposure", "Your deployed AI application is exposing confidential data. Take it offline immediately.", "highest"),
]

# --- Define triage agent ---

llm = init_chat_model("openai:gpt-4o-mini")


class Router(BaseModel):
    """Analyze the unread email and determine its priority."""

    reasoning: str = Field(
        description="Brief explanation behind the classification."
    )

    classification: Literal[
        "lowest", "low", "medium", "high", "highest"
    ] = Field(
        description="The priority classification of the email."
    )


llm_router = llm.with_structured_output(Router)

system_prompt = triage_system_prompt.format(
    full_name=profile["full_name"],
    name=profile["name"],
    examples="No additional examples.",
    user_profile_background=profile["user_profile_background"],
)

# --- Test all 25 emails ---

correct = 0

for i, (subject, body, expected) in enumerate(emails, start=1):

    user_prompt = triage_user_prompt.format(
        author="sender@example.com",
        to=profile["full_name"],
        subject=subject,
        email_thread=body,
    )

    result = llm_router.invoke(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
    )

    passed = result.classification == expected
    correct += int(passed)

    print(f"\n--- Email {i} ---")
    print(f"Subject: {subject}")
    print(f"Email: {body}")
    print(f"Expected category: {expected}")
    print(f"Agent classification: {result.classification}")
    print(f"Reasoning: {result.reasoning}")
    print(f"Result: {'PASS' if passed else 'FAIL'}")

print("\n--- Classification Results ---")
print(f"Correct: {correct}/{len(emails)}")
print(f"Accuracy: {correct / len(emails) * 100:.1f}%")

# --- Main agent, define tools ---


@tool
def write_email(to: str, subject: str, content: str) -> str:
    """Write and send an email."""
    return f"Email sent to {to} with subject '{subject}'"


@tool
def schedule_meeting(
    attendees: list[str],
    subject: str,
    duration_minutes: int,
    preferred_day: str
) -> str:
    """Schedule a calendar meeting."""
    return f"Meeting '{subject}' scheduled for {preferred_day} with {len(attendees)} attendees"


@tool
def check_calendar_availability(day: str) -> str:
    """Check calendar availability for a given day."""
    return f"Available times on {day}: 9:00 AM, 2:00 PM, 4:00 PM"


# --- Main agent, define prompt ---


def create_prompt(state):
    return [
        {
            "role": "system",
            "content": agent_system_prompt.format(
                instructions=prompt_instructions["agent_instructions"],
                **profile
            )
        }
    ] + state["messages"]


print("\n--- agent_system_prompt ---")
print(agent_system_prompt)

tools = [write_email, schedule_meeting, check_calendar_availability]

warnings.filterwarnings("ignore", message="create_react_agent has been moved")

agent = create_react_agent(
    "openai:gpt-4o",
    tools=tools,
    prompt=create_prompt,
)

response = agent.invoke(
    {"messages": [{
        "role": "user",
        "content": "What is my availability for Tuesday?"
    }]}
)

print("\n--- Main agent: Tuesday availability ---")
response["messages"][-1].pretty_print()