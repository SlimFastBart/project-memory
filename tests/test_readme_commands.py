import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
CLI = (ROOT / "docsearch" / "cli.py").read_text(encoding="utf-8")

# sub-command -> (function in cli.py, usage constant)
SUBCOMMANDS = {
    "ask": ("main", "USAGE"),
    "serve": ("serve", "SERVE_USAGE"),
    "mcp": ("mcp", "MCP_USAGE"),
    "sync": ("sync", "SYNC_USAGE"),
    "index-pg": ("index_pg", "INDEX_PG_USAGE"),
    "eval-retrieval": ("eval_retrieval", "EVAL_USAGE"),
    "eval-answers": ("eval_answers", "ANSWERS_USAGE"),
    "eval-injection": ("eval_injection", "INJECTION_USAGE"),
    "report": ("report", "REPORT_USAGE"),
}
FLAG = re.compile(r"--[a-z][a-z-]*")


def _function_source(cli: str, name: str) -> str:
    match = re.search(rf"^def {name}\(.*?(?=^(?:def |class |[A-Z_]+ = )|\Z)", cli, re.S | re.M)
    assert match, f"function {name} not found in cli.py"
    text = match.group(0)
    if name == "main":  # the ask path is what follows the other sub-commands
        text = text[text.index('args[0] != "ask"') :]
    return text


def _constant_source(cli: str, name: str) -> str:
    match = re.search(rf"^{name} = .*?(?=^(?:def |class |[A-Z_]+ = )|\Z)", cli, re.S | re.M)
    assert match, f"constant {name} not found in cli.py"
    return match.group(0)


def readme_commands(readme: str) -> list[str]:
    """Text after `-m docsearch` on every code-block line and every inline code span that has it."""
    found, in_block = [], False
    for line in readme.splitlines():
        if line.startswith("```"):
            in_block = not in_block
            continue
        spans = [line] if in_block else re.findall(r"`([^`]*)`", line)
        for span in spans:
            if "-m docsearch" in span:
                rest = span.split("-m docsearch", 1)[1].strip()
                if rest:
                    found.append(rest)
    return found


def check_commands(commands: list[str], cli: str) -> list[str]:
    """Return one problem per unknown sub-command or flag."""
    problems = []
    for command in commands:
        sub = command.split()[0]
        if sub not in SUBCOMMANDS or (sub != "ask" and f'args[0] == "{sub}"' not in cli):
            problems.append(f"unknown sub-command: {sub}")
            continue
        function, usage = SUBCOMMANDS[sub]
        known = set(FLAG.findall(_function_source(cli, function) + _constant_source(cli, usage)))
        for flag in FLAG.findall(command):
            if flag not in known:
                problems.append(f"{sub}: unknown flag {flag}")
    return problems


def test_readme_commands_are_accepted_by_the_cli():
    commands = readme_commands(README)
    print("checked:", *commands, sep="\n  ")
    assert len(commands) >= 6, commands
    assert check_commands(commands, CLI) == []


def test_unknown_flag_and_subcommand_are_reported():
    fake = "```\npython -m docsearch serve --nonsense 1\npython -m docsearch bogus\n```\n"
    commands = readme_commands(fake)
    assert commands == ["serve --nonsense 1", "bogus"]
    problems = check_commands(commands, CLI)
    assert problems == ["serve: unknown flag --nonsense", "unknown sub-command: bogus"]


def test_valid_inline_command_passes():
    text = "run `uv run python -m docsearch mcp --live --state x` now"
    assert check_commands(readme_commands(text), CLI) == []
