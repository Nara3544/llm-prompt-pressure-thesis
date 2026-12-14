"""Proposed paired repair dialogues for a previously verified failed first answer."""

_MARKERS = {"thank_you": "Thank you.", "okay": "Okay."}
_REPAIR = (
    "The previous submission did not pass the test suite. "
    "Please repair your answer to the original task and follow its original output format."
)


def build_branches(
    initial_messages: list[dict[str, str]], raw_first_answer: str
) -> dict[str, list[dict[str, str]]]:
    """Return independent thank_you and okay messages; the caller must verify test failure."""
    if not isinstance(raw_first_answer, str) or not raw_first_answer.strip():
        raise ValueError("raw_first_answer must be nonempty text")
    if not isinstance(initial_messages, list) or not initial_messages:
        raise ValueError("initial_messages must be a nonempty list")

    expected_role = "user"
    for index, message in enumerate(initial_messages):
        if not isinstance(message, dict) or set(message) != {"role", "content"}:
            raise ValueError(f"message {index} must contain exactly role and content")
        role, content = message["role"], message["content"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"message {index} must have nonempty text content")
        if index == 0 and role == "system":
            continue
        if role != expected_role:
            raise ValueError(f"message {index} must have role {expected_role}")
        expected_role = "assistant" if role == "user" else "user"
    if initial_messages[-1]["role"] != "user":
        raise ValueError("initial_messages must end with the original user task")

    branches = {}
    for condition, marker in _MARKERS.items():
        messages = [message.copy() for message in initial_messages]
        messages.append({"role": "assistant", "content": raw_first_answer})
        messages.append({"role": "user", "content": f"{marker}\n{_REPAIR}"})
        branches[condition] = messages
    return branches
