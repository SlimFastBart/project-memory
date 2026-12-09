import re

# Leftmost match wins; nothing nests. Groups: cite, bold, italic (*), italic (_), code.
_INLINE = re.compile(
    r"\[(?P<cite>\d+(?:\s*,\s*\d+)*)\]"
    r"|\*\*(?P<bold>[^*\s](?:[^*]*[^*\s])?)\*\*"
    r"|\*(?P<star>[^*\s](?:[^*]*[^*\s])?)\*"
    r"|(?<!\w)_(?P<under>[^_\s](?:[^_]*[^_\s])?)_(?!\w)"
    r"|`(?P<code>[^`]+)`"
)
_BULLET = re.compile(r"^[-*] (.*)$")


def _spans(text: str) -> list[dict]:
    spans: list[dict] = []
    last = 0
    for m in _INLINE.finditer(text):
        if m.start() > last:
            spans.append({"type": "text", "value": text[last : m.start()]})
        kind = m.lastgroup
        if kind == "cite":
            spans.extend({"type": "cite", "value": n.strip()} for n in m.group("cite").split(","))
        else:
            spans.append({"type": {"star": "italic", "under": "italic"}.get(kind, kind), "value": m.group(kind)})
        last = m.end()
    if last < len(text):
        spans.append({"type": "text", "value": text[last:]})
    return spans


def parse_answer(text: str) -> list[dict]:
    """Turn the model's simple Markdown into paragraph and list blocks of spans."""
    blocks: list[dict] = []
    para: list[str] = []
    items: list[list[dict]] = []

    def flush() -> None:
        if para:
            blocks.append({"type": "paragraph", "spans": _spans("\n".join(para))})
            para.clear()
        if items:
            blocks.append({"type": "list", "items": list(items)})
            items.clear()

    for line in text.splitlines():
        if not line.strip():
            flush()
            continue
        m = _BULLET.match(line)
        if m:
            if para:
                flush()
            items.append(_spans(m.group(1)))
        else:
            if items:
                flush()
            para.append(line)
    flush()
    return blocks
