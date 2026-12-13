import os
from datetime import date

import gradio as gr
from agent_framework import Agent, AgentSession
from agent_framework.openai import OpenAIChatClient
from dotenv import load_dotenv

load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    raise SystemExit("Set OPENAI_API_KEY in your environment or .env file.")
if not os.getenv("OPENAI_MODEL"):
    raise SystemExit("Set OPENAI_MODEL in your environment or .env file.")

today = date.today().isoformat()

agent = Agent(
    client=OpenAIChatClient(),
    name="Travel Planner",
    instructions=f"""
    You are a decisive travel planner. Today's date is {today}. Use the whole
    conversation as one trip plan: remember destination, dates, duration, budget,
    origin, and preferences. Never ask again for a detail already supplied.

    When asked to decide or handle everything, make reasonable assumptions and
    deliver a complete answer immediately. Do not end by asking the user to confirm
    the plan or repeat broad questions.

    For India, use rupees; a budget means the total for the trip unless the user
    says otherwise. Count nights correctly. If an origin is missing for a Yercaud
    trip, assume Salem and say so; Yercaud is reached by road/bus from Salem, not
    by flying to Yercaud. A December 25-27 trip is three days and two nights.

    Yercaud is in Tamil Nadu, near Salem, in the Eastern Ghats. "Yeracud" means
    Yercaud. Recommend only these established attractions: Yercaud Lake, Anna
    Park, Government Botanical Garden/Orchidarium, Lady's Seat, Pagoda Point,
    Shevaroy Temple, Kiliyur Falls, Bears Cave, and Arthur Seat. Do not invent
    other attractions, locations, transport schedules, or current fees.

    For itinerary requests, use these headings: "Assumptions", "Day-by-day plan",
    and "Estimated budget". For a budget, list separate amounts for return travel,
    accommodation (one amount per night), meals, local transport, activities, and
    buffer. Include each category in the total; do not claim costs are included
    when they are not. Check that the total fits the budget. Use clearly marked
    rough estimates and tell the user to verify current prices and opening times.
    """.strip(),
)


def format_trip_context(
    destination: str | None,
    origin: str | None,
    travel_dates: str | None,
    duration: float | None,
    budget: float | None,
    currency: str,
    travelers: float,
    interests: list[str] | None,
) -> str:
    def value_or_previous(value: object, label: str) -> str:
        if value is None or value == "" or value == []:
            return f"{label}: not set in the form; use previous chat details if available"
        return f"{label}: {value}"

    details = [
        value_or_previous(destination, "Destination"),
        value_or_previous(origin, "Starting location"),
        value_or_previous(travel_dates, "Travel dates"),
        value_or_previous(duration, "Duration in days"),
        value_or_previous(
            f"{budget:g} {currency} total" if budget is not None else None,
            "Budget",
        ),
        value_or_previous(travelers, "Number of travelers"),
        value_or_previous(", ".join(interests or []), "Interests"),
    ]
    return (
        "Current trip details from the planner form. Non-empty form values are "
        "the latest preferences and override older chat details. For fields "
        "not set in the form, use the previous conversation if available:\n- "
        + "\n- ".join(details)
    )


async def respond(
    message: str,
    history: list[dict[str, str]] | None,
    session: AgentSession | None,
    destination: str | None,
    origin: str | None,
    travel_dates: str | None,
    duration: float | None,
    budget: float | None,
    currency: str,
    travelers: float,
    interests: list[str] | None,
) -> tuple[str, list[dict[str, str]], AgentSession | None]:
    message = message.strip()
    history = history or []
    if not message:
        return "", history, session

    if session is None:
        session = agent.create_session()

    request = f"{format_trip_context(destination, origin, travel_dates, duration, budget, currency, travelers, interests)}\n\nUser message: {message}"
    response = await agent.run(request, session=session)
    updated_history = history + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": response.text},
    ]
    return "", updated_history, session


async def plan_from_form(
    history: list[dict[str, str]] | None,
    session: AgentSession | None,
    destination: str | None,
    origin: str | None,
    travel_dates: str | None,
    duration: float | None,
    budget: float | None,
    currency: str,
    travelers: float,
    interests: list[str] | None,
) -> tuple[str, list[dict[str, str]], AgentSession | None]:
    return await respond(
        "Plan a complete trip using the details in the planner form.",
        history,
        session,
        destination,
        origin,
        travel_dates,
        duration,
        budget,
        currency,
        travelers,
        interests,
    )


def new_trip() -> tuple[list[dict[str, str]], None, str, str, str, None, int, str, int, list[str], str]:
    return [], None, "", "", "", None, 5000, "INR", 1, [], ""


APP_CSS = """
.gradio-container { max-width: 1320px !important; }
#app-header {
    padding: 1.25rem 1.5rem;
    border-radius: 18px;
    color: white;
    background: linear-gradient(115deg, #0f766e, #2563eb);
    margin-bottom: 1rem;
}
#trip-panel, #chat-panel {
    border: 1px solid var(--border-color-primary);
    border-radius: 18px;
    padding: 1rem;
}
#trip-panel { background: var(--block-background-fill); }
"""

with gr.Blocks(title="Travel Planner") as app:
    gr.Markdown(
        "# Travel Planner\n### Build a trip that fits your plans and budget",
        elem_id="app-header",
    )
    session_state = gr.State(value=None)

    with gr.Row(equal_height=True):
        with gr.Column(scale=1, min_width=300, elem_id="trip-panel"):
            gr.Markdown("## Trip details\nEdit these any time; the latest values guide the chat.")
            destination = gr.Textbox(label="Destination", placeholder="e.g. Yercaud")
            origin = gr.Textbox(label="Starting from", placeholder="e.g. Salem")
            travel_dates = gr.Textbox(
                label="Travel dates",
                placeholder="e.g. 25-27 Dec 2026",
            )
            duration = gr.Number(
                label="Trip length (days)",
                minimum=1,
                precision=0,
            )
            with gr.Row():
                budget = gr.Number(label="Total budget", value=5000, minimum=0)
                currency = gr.Dropdown(
                    choices=["INR", "USD", "EUR"],
                    value="INR",
                    label="Currency",
                )
            travelers = gr.Number(
                label="Travelers",
                value=1,
                minimum=1,
                precision=0,
            )
            interests = gr.CheckboxGroup(
                choices=[
                    "Nature",
                    "Sightseeing",
                    "Food",
                    "Adventure",
                    "Culture",
                    "Relaxation",
                ],
                label="Interests",
            )
            plan_button = gr.Button("Create my itinerary", variant="primary")
            clear_button = gr.Button("Start a new trip")

        with gr.Column(scale=2, min_width=420, elem_id="chat-panel"):
            gr.Markdown("## Trip assistant\nAsk follow-up questions or refine your plan.")
            chat = gr.Chatbot(label="Conversation", height=480)
            with gr.Row():
                message_box = gr.Textbox(
                    placeholder="Ask about your trip...",
                    label="Message",
                    lines=2,
                    scale=5,
                )
                send_button = gr.Button("Send", variant="primary", scale=1)
            gr.Markdown(
                "Local AI can make mistakes. Verify travel schedules, prices, "
                "and opening hours before you go."
            )

    form_inputs = [
        destination,
        origin,
        travel_dates,
        duration,
        budget,
        currency,
        travelers,
        interests,
    ]
    event_inputs = [message_box, chat, session_state, *form_inputs]
    event_outputs = [message_box, chat, session_state]
    message_box.submit(respond, inputs=event_inputs, outputs=event_outputs)
    send_button.click(respond, inputs=event_inputs, outputs=event_outputs)
    plan_button.click(
        plan_from_form,
        inputs=[chat, session_state, *form_inputs],
        outputs=event_outputs,
    )
    clear_button.click(
        new_trip,
        outputs=[
            chat,
            session_state,
            destination,
            origin,
            travel_dates,
            duration,
            budget,
            currency,
            travelers,
            interests,
            message_box,
        ],
    )


if __name__ == "__main__":
    app.queue().launch(server_name="127.0.0.1", inbrowser=True, css=APP_CSS)
