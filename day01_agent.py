import json
import anthropic

client = anthropic.Anthropic()
MODEL = "claude-sonnet-4-6"

# ---------- Tool implementation ----------

def get_emails() -> list[dict]:
    """Return hardcoded fake emails — stands in for a real Gmail/IMAP call."""
    return [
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


# ---------- Tool schema (what we tell Claude) ----------

TOOLS = [
    {
        "name": "get_emails",
        "description": (
            "Fetches the user's unread emails. "
            "Returns a list of email objects with id, from, subject, body, and read fields."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},   # no parameters needed
            "required": [],
        },
    }
]

# ---------- Tool dispatcher ----------

TOOL_MAP = {"get_emails": lambda _: get_emails()}


def run_tool(name: str, tool_input: dict):
    fn = TOOL_MAP.get(name)
    if fn is None:
        raise ValueError(f"Unknown tool: {name}")
    return fn(tool_input)


# ---------- Agent loop ----------

def run_agent(user_message: str) -> str:
    print(f"\n[USER] {user_message}\n")

    messages = [{"role": "user", "content": user_message}]

    # Agentic loop: keep calling Claude until it stops asking for tools
    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=(
                "You are a helpful personal assistant. "
                "When asked about emails, use the get_emails tool to retrieve them, "
                "then summarize clearly and concisely."
            ),
            tools=TOOLS,
            messages=messages,
        )
        print(response)
        print(f"[CLAUDE] stop_reason={response.stop_reason}")

        # Collect any tool calls and text from this response
        tool_results = []
        for block in response.content:
            if block.type == "text":
                print(f"[CLAUDE TEXT] {block.text}")
            elif block.type == "tool_use":
                print(f"[TOOL CALL] {block.name}({json.dumps(block.input)})")
                result = run_tool(block.name, block.input)
                print(f"[TOOL RESULT] {json.dumps(result, indent=2)}")
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result),
                })

        if response.stop_reason == "end_turn":
            # Claude is done — extract final text
            final = next(
                (b.text for b in response.content if b.type == "text"), ""
            )
            print(f"\n[FINAL ANSWER]\n{final}")
            return final

        if response.stop_reason == "tool_use":
            # Append Claude's response and the tool results, then loop
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})
            # Loop continues → Claude sees the results and decides what to do next


if __name__ == "__main__":
    run_agent("Summarize my unread emails.")
