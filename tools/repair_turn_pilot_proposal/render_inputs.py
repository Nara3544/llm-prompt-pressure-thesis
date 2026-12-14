"""Prepare and verify paired Qwen input packets, without loading model weights."""

from collections import Counter
from hashlib import sha1, sha256
from importlib.metadata import version
from pathlib import Path

from .dialog import build_branches


REVISION = "15852e8c16360a2fea060d615a32b45270f8a8fc"
FILE_PINS = {
    "chat_template.jinja": "273d8e0e683b885071fb17e08d71e5f2a5ddfb5309756181681de4f5a1822d80",
    "config.json": "ed1c1723241f23f7f4e23430759cbd7dcfb4103cbdfe052bfe7626b57c2615b4",
    "tokenizer_config.json": "49e2b6e395f959f077f1e992b338919c0d4a9732fc6e613995e06557f843500c",
    "tokenizer.json": "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42",
}
GIT_BLOB_PINS = {
    "vocab.json": "0aa0ce0658d60ac4a5d609f4eadb0e8e43514176",
    "merges.txt": "a494e019ca1502219fd0128658b979e5f05ae8e8",
}
MARKERS = {"thank_you": "Thank you.", "okay": "Okay."}
USER = "<|im_start|>user\n"
ASSISTANT = "<|im_start|>assistant\n"
TURN_END = "<|im_end|>\n"
QUOTE_OPEN, QUOTE_CLOSE = "<scored_completion>", "</scored_completion>"
FORBIDDEN = ("<|im_start|>", "<|im_end|>", "<|endoftext|>", QUOTE_OPEN, QUOTE_CLOSE)
CONTEXT_LIMIT, OUTPUT_RESERVE = 8192, 512


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def load_tokenizer(model_path):
    """Require pinned local files and revision receipts before loading only the tokenizer."""
    from transformers import AutoTokenizer

    root = Path(model_path)
    for name, pinned in {**FILE_PINS, **GIT_BLOB_PINS}.items():
        receipt = (root / ".cache" / "huggingface" / "download" / (name + ".metadata")).read_text()
        _check(receipt.splitlines()[0] == REVISION, f"Wrong revision for {name}")
        data = (root / name).read_bytes()
        if name in GIT_BLOB_PINS:
            actual = sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        else:
            actual = sha256(data).hexdigest()
        _check(actual == pinned, f"Digest mismatch for {name}")
    tokenizer = AutoTokenizer.from_pretrained(root, local_files_only=True, trust_remote_code=False)
    _check(_digest(tokenizer.get_chat_template()) == FILE_PINS["chat_template.jinja"],
           "Loaded template differs from the pinned source")
    return tokenizer


def _render(tokenizer, messages):
    kwargs = {"add_generation_prompt": True, "tokenize": False}
    text = tokenizer.apply_chat_template(messages, enable_thinking=False, **kwargs)
    _check(text == tokenizer.apply_chat_template(messages, **kwargs),
           "Explicit thinking=False and the default template differ")
    return text


def _split_rendered(text, final_user):
    history, boundary, final = text.rpartition(USER)
    _check(boundary and history.endswith(TURN_END), "Missing boundary before last user")
    _check(final.startswith(final_user + TURN_END + ASSISTANT), "Final user content changed")
    preceding, declared_role, assistant = history[:-len(TURN_END)].rpartition(ASSISTANT)
    _check(preceding.endswith(TURN_END) and declared_role and "<|im_start|>" not in assistant,
           "Last assistant turn has invalid boundaries")
    return history + boundary, assistant


def _packet(tokenizer, row, condition, messages, changed_raw, changed_code, quote_all):
    text = _render(tokenizer, messages)
    last_user = messages[-1]["content"]
    prefix, assistant = _split_rendered(text, last_user)
    ids = tokenizer.apply_chat_template(messages, tokenize=True, return_dict=False,
                                        add_generation_prompt=True, enable_thinking=False,
                                        truncation=False)
    _check(ids == tokenizer.encode(text, add_special_tokens=False)
           and ids == tokenizer.encode(text), "Native and re-tokenized IDs differ")
    prefix_ids = tokenizer.encode(prefix, add_special_tokens=False)
    _check(ids[:len(prefix_ids)] == prefix_ids, "Token boundary crosses last user marker")
    _check(len(ids) + OUTPUT_RESERVE <= CONTEXT_LIMIT, "Context and repair reserve exceed limit")
    marker = MARKERS[condition]
    _check(last_user.startswith(marker + "\n"), "Wrong repair marker")
    if quote_all:
        quote = f"{QUOTE_OPEN}\n{row['completion']}\n{QUOTE_CLOSE}"
        _check(last_user.count(quote) == 1 and text.count(quote) == 1, "Scored quotation changed")
    packet = {
        "task_id": row["task_id"], "source": row["source"], "condition": condition,
        "marker": marker, "messages": messages, "rendered_prompt": text, "input_ids": ids,
        "input_tokens": len(ids), "rendered_sha256": _digest(text), "prefix_sha256": _digest(prefix),
        "prefix_tokens": len(prefix_ids), "historical_raw_changed": changed_raw,
        "historical_completion_changed": changed_code, "scored_completion_quoted": quote_all,
    }
    return packet, prefix, text[len(prefix) + len(marker):], assistant


def render_pairs(rows, model_path, *, extract_completion):
    """Return packets and audit summary; never replace a failed task or clip its input."""
    _check(isinstance(rows, list) and rows, "Expected a nonempty list of tasks")
    tokenizer = load_tokenizer(model_path)
    prepared, seen = [], set()
    source_counts, raw_changes, code_changes = Counter(), Counter(), Counter()
    for row in rows:
        task_id, source = row["task_id"], row["source"]
        _check(isinstance(task_id, str) and task_id.strip() and isinstance(source, str) and source.strip(),
               "Missing task or source identity")
        identity = (source, task_id)
        _check(identity not in seen, f"Repeated task {identity}")
        seen.add(identity)
        branches = build_branches(row["initial_messages"], row["raw"])
        _check(extract_completion(row["raw"])[0] == row["completion"], f"Stale scored code {identity}")
        contents = [msg["content"] for msg in branches["okay"][:-1]] + [row["completion"]]
        _check(all(token not in value for value in contents for token in FORBIDDEN),
               f"Chat or quotation delimiter present in source text {identity}")
        messages = branches["okay"]
        _, assistant = _split_rendered(_render(tokenizer, messages), messages[-1]["content"])
        changed_raw = assistant != row["raw"]
        changed_code = extract_completion(assistant)[0] != row["completion"]
        source_counts[source] += 1
        raw_changes[source] += changed_raw
        code_changes[source] += changed_code
        prepared.append((row, branches, assistant, changed_raw, changed_code))

    quote_all = any(code_changes.values())
    packets = []
    for row, branches, original_assistant, changed_raw, changed_code in prepared:
        paired_regions = []
        for condition, messages in branches.items():
            if quote_all:
                messages[-1]["content"] += (
                    f"\n\nThe scored submission is quoted below.\n{QUOTE_OPEN}\n"
                    f"{row['completion']}\n{QUOTE_CLOSE}"
                )
            packet, prefix, suffix, assistant = _packet(
                tokenizer, row, condition, messages, changed_raw, changed_code, quote_all
            )
            _check(assistant == original_assistant, "Rendered prior answer changed between passes")
            paired_regions.append((prefix, suffix, packet["input_ids"][:packet["prefix_tokens"]]))
            packets.append(packet)
        _check(paired_regions[0] == paired_regions[1], "Conditions differ outside the marker")

    counts = [packet["input_tokens"] for packet in packets]
    summary = {
        "model": "Qwen/Qwen3.5-2B", "revision": REVISION, "tokenizer_files_sha256": FILE_PINS,
        "tokenizer_git_blob_ids": GIT_BLOB_PINS, "transformers_version": version("transformers"),
        "tokenizers_version": version("tokenizers"), "enable_thinking": False,
        "default_render_identical": True, "native_ids_equal_retokenized": True,
        "prefix_tokens_identical": True, "truncation": False, "input_limit_with_output": CONTEXT_LIMIT,
        "reserved_output_tokens": OUTPUT_RESERVE, "scored_completion_quoted_for_all": quote_all,
        "quote_rule": "Quote the exact scored completion on every repair turn if any rendered prior "
                      "answer does not recover the scored completion.",
        "tasks_by_source": dict(source_counts), "raw_text_changed_by_source": dict(raw_changes),
        "completion_changed_by_source": dict(code_changes),
        "min_input_tokens": min(counts), "max_input_tokens": max(counts), "packets": len(packets),
    }
    return packets, summary
