import json
import anthropic

client = anthropic.Anthropic()
MODEL = "claude-sonnet-4-6"

FAKE_EMAILS = [
    {
        "id": "001",
        "from": "boss@company.com",
        "subject": "Q3 roadmap review — needs your input",
        "body": "Please review the attached doc and share feedback by Friday.",
        "read": False,
    },
    {
        "id": "002",
        "from": "newsletter@techdigest.io",
        "subject": "This week in AI",
        "body": "Top stories: LLM benchmarks, new robotics breakthroughs, open-source releases.",
        "read": False,
    },
    {
        "id": "003",
        "from": "alice@friend.com",
        "subject": "Dinner Saturday?",
        "body": "Hey! Are you free Saturday evening? Thinking 7pm at the usual spot.",
        "read": False,
    },
]


# ---------- Tool implementations ----------

def get_emails() -> list[dict]:
    return FAKE_EMAILS


def draft_reply(email_id: str, body: str) -> dict:
    email = next((e for e in FAKE_EMAILS if e["id"] == email_id), None)
    if email is None:
        return {"ok": False, "error": f"No email with id {email_id!r}"}
    return {
        "ok": True,
        "draft_id": f"draft_{email_id}",
        "to": email["from"],
        "subject": f"Re: {email['subject']}",
        "body": body,
    }


# ---------- Tool schemas ----------

TOOLS = [
    {
        "name": "get_emails",
        "description": (
            "Fetches the user's unread emails. "
            "Returns a list of email objects with id, from, subject, body, and read fields."
        ),
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "draft_reply",
        "description": (
            "Saves a draft reply to a specific email. "
            "Use this when the user wants to respond to or reply to an email. "
            "You must know the email_id before calling this — fetch emails first if needed."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "email_id": {
                    "type": "string",
                    "description": "The id field of the email being replied to.",
                },
                "body": {
                    "type": "string",
                    "description": "The full text of the reply.",
                },
            },
            "required": ["email_id", "body"],
        },
    },
]

SYSTEM = (
    "You are a helpful personal email assistant. "
    "You have two tools: get_emails to read unread emails, and draft_reply to compose a reply. "
    "Always fetch emails before drafting a reply so you know which id to use. "
    "Be concise."
)


# ---------- Tool dispatcher ----------

def _run_tool(name: str, tool_input: dict):
    if name == "get_emails":
        return get_emails()
    if name == "draft_reply":
        return draft_reply(tool_input["email_id"], tool_input["body"])
    raise ValueError(f"Unknown tool: {name}")


# ---------- Public interface ----------

def run_agent(user_message: str, history: list[dict] | None = None) -> str:
    """Run the agent and return the complete final text response."""
    messages = list(history or [])
    messages.append({"role": "user", "content": user_message})

    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
        )

        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                result = _run_tool(block.name, block.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result),
                })

        if response.stop_reason == "end_turn":
            return next(
                (b.text for b in response.content if b.type == "text"), ""
            )

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})


def stream_agent(user_message: str, history: list[dict] | None = None):
    """
    Generator that yields text chunks of the final response.

    Tool-call turns run synchronously — we need the full message to know
    which tool to invoke. Only the final text turn is truly streamed.
    """
    messages = list(history or [])
    messages.append({"role": "user", "content": user_message})

    # Run tool-call turns non-streaming until we're ready for the final response.
    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
        )

        if response.stop_reason == "end_turn":
            # No tools were involved — yield the whole text as one chunk.
            text = next((b.text for b in response.content if b.type == "text"), "")
            if text:
                yield text
            return

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = _run_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result),
                    })
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

            # Stream the response to these tool results.
            # If Claude asks for more tools inside the stream, handle them too.
            yield from _stream_response(messages)
            return


def _stream_response(messages: list[dict]):
    """Stream one LLM turn, recursing if it triggers more tool calls."""
    with client.messages.stream(
        model=MODEL,
        max_tokens=1024,
        system=SYSTEM,
        tools=TOOLS,
        messages=messages,
    ) as stream:
        for chunk in stream.text_stream:
            yield chunk

        final = stream.get_final_message()
        if final.stop_reason == "tool_use":
            tool_results = []
            for block in final.content:
                if block.type == "tool_use":
                    result = _run_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result),
                    })
            messages.append({"role": "assistant", "content": final.content})
            messages.append({"role": "user", "content": tool_results})
            yield from _stream_response(messages)
