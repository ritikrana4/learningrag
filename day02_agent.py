import json
import anthropic

client = anthropic.Anthropic()
MODEL = "claude-sonnet-4-6"

# ---------- Tool implementations ----------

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


def get_emails() -> list[dict]:
    return FAKE_EMAILS


def draft_reply(email_id: str, body: str) -> dict:
    """Pretend to save a draft. In a real app this would call the Gmail API."""
    email = next((e for e in FAKE_EMAILS if e["id"] == email_id), None)
    if email is None:
        return {"ok": False, "error": f"No email with id {email_id!r}"}
    draft = {
        "ok": True,
        "draft_id": f"draft_{email_id}",
        "to": email["from"],
        "subject": f"Re: {email['subject']}",
        "body": body,
    }
    print(f"\n  [DRAFT SAVED] → {draft}\n")
    return draft


# ---------- Tool schemas ----------

TOOLS = [
    {
        "name": "get_emails",
        "description": (
            "Fetches the user's unread emails. "
            "Returns a list of email objects with id, from, subject, body, and read fields."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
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

# ---------- Tool dispatcher ----------

def run_tool(name: str, tool_input: dict):
    if name == "get_emails":
        return get_emails()
    if name == "draft_reply":
        return draft_reply(tool_input["email_id"], tool_input["body"])
    raise ValueError(f"Unknown tool: {name}")


# ---------- Agent loop ----------

SYSTEM = (
    "You are a helpful personal email assistant. "
    "You have two tools: get_emails to read unread emails, and draft_reply to compose a reply. "
    "Always fetch emails before drafting a reply so you know which id to use. "
    "Be concise."
)


def run_agent(user_message: str) -> str:
    print(f"\n{'='*60}")
    print(f"[USER] {user_message}")
    print(f"{'='*60}\n")

    messages = [{"role": "user", "content": user_message}]

    turn = 0
    while True:
        turn += 1
        print(f"--- Turn {turn} ---")

        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
        )

        print(f"stop_reason : {response.stop_reason}")
        print(f"content blocks: {[b.type for b in response.content]}")

        tool_results = []
        for block in response.content:
            if block.type == "text":
                print(f"[CLAUDE TEXT] {block.text}")
            elif block.type == "tool_use":
                print(f"[TOOL CALL]   {block.name}({json.dumps(block.input)})")
                result = run_tool(block.name, block.input)
                print(f"[TOOL RESULT] {json.dumps(result, indent=2)}")
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result),
                })

        if response.stop_reason == "end_turn":
            final = next((b.text for b in response.content if b.type == "text"), "")
            print(f"\n[FINAL]\n{final}\n")
            return final

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})


if __name__ == "__main__":
    # Scenario A: read-only — should only call get_emails
    run_agent("Summarize my unread emails.")

    print("\n\n")

    # Scenario B: action — should call get_emails THEN draft_reply
    run_agent("Draft a polite reply to Alice's dinner email saying I'll be there.")
