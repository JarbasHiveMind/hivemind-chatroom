#!/usr/bin/env python3
"""Compare the tables and examples of the pages with the source. Standard library only."""
import ast
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "hivemind_chatroom"


def tree(name):
    return ast.parse((PACKAGE / name).read_text(encoding="utf-8"))


def define(module, name):
    return next(n for n in ast.walk(module)
                if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name == name)


def defaults(function):
    """Argument name -> default source text, or None."""
    names = [a.arg for a in function.args.args]
    values = [None] * (len(names) - len(function.args.defaults))
    values += [ast.unparse(d) for d in function.args.defaults]
    return dict(zip(names, values))


def table(page, first, second):
    """Rows of the table of `page` whose header starts with these two cells."""
    rows, inside = [], False
    for line in (ROOT / page).read_text(encoding="utf-8").splitlines():
        cells = [c.strip().replace("`", "") for c in line.strip("|").split("|")]
        if not line.startswith("|"):
            inside = False
        elif cells[:2] == [first, second]:
            inside = True
        elif inside and not set(cells[0]) <= {"-"}:
            rows.append(cells)
    return rows


failures = []


def present(label, text, page):
    print(f"looked for {label} in {page}")
    if text not in (ROOT / page).read_text(encoding="utf-8"):
        failures.append(f"{label}: {text!r} is not in {page}")


def same(label, documented, source):
    print(f"compared {label}: {len(source)}")
    if documented != source:
        failures.append(f"{label}: pages {documented!r}, source {source!r}")


node, translate, demo, init = map(tree, ("node.py", "translate.py", "demo.py", "__init__.py"))
chat_node = define(node, "ChatNode")

fields = {}
for item in chat_node.body:
    if not isinstance(item, ast.AnnAssign) or item.target.id.startswith("_"):
        continue
    value = ast.unparse(item.value) if item.value else "required"
    fields[item.target.id] = "{}" if value == "field(default_factory=dict)" else value
same("ChatNode fields",
     {r[0]: r[1] for r in table("docs/chatnode.md", "Field", "Default")}, fields)

methods = {}
for item in chat_node.body:
    if not isinstance(item, ast.FunctionDef) or item.name.startswith("_"):
        continue
    args = [f"{k}={v}" if v else k for k, v in defaults(item).items() if k != "self"]
    text = ", ".join(args) or "none"
    if any(ast.unparse(d) == "property" for d in item.decorator_list):
        text += " (property)"
    methods[item.name] = text
same("ChatNode methods",
     {r[0]: r[1] for r in table("docs/chatnode.md", "Name", "Arguments")}, methods)

params = {k: v or "required" for k, v in defaults(define(translate, "server_translator")).items()}
same("server_translator parameters",
     {r[0]: r[1] for r in table("docs/chatnode.md", "Parameter", "Default")}, params)

exports = next(ast.literal_eval(n.value) for n in init.body
               if isinstance(n, ast.Assign) and n.targets[0].id == "__all__")
same("public names",
     sorted(r[0] for r in table("docs/chatnode.md", "Name", "What it is")), sorted(exports))

chat_type = next(n.value.value for n in node.body
                 if isinstance(n, ast.Assign) and n.targets[0].id == "CHAT_TYPE")
keys = next([k.value for k in n.keys]
            for n in ast.walk(define(node, "_envelope")) if isinstance(n, ast.Dict))
same("message data keys",
     [r[0] for r in table("docs/how-it-works.md", "Key", "Value")], keys)
for page in ("docs/how-it-works.md", "docs/chatnode.md"):
    present("message type", chat_type, page)

env = {}
for n in ast.walk(demo):
    if isinstance(n, ast.Call) and ast.unparse(n.func) == "os.environ.get":
        env[n.args[0].value] = n.args[1].value
same("demo variables",
     {r[0]: r[1] for r in table("docs/tutorial.md", "Variable", "Default")}, env)

members = next(ast.literal_eval(n.value) for n in demo.body
               if isinstance(n, ast.Assign) and n.targets[0].id == "PARTICIPANTS")
same("demo members",
     [(r[0], r[1], r[2], r[3]) for r in table("docs/tutorial.md", "Member", "Language")],
     [(name, lang, str(port), key) for name, lang, key, _, port in members])

sent, headings = [], []
for statement in define(demo, "main").body:
    if not (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)):
        continue
    call = statement.value
    if isinstance(call.func, ast.Attribute) and call.func.attr in ("say", "dm"):
        sender = call.func.value.slice.value
        if call.func.attr == "say":
            sent.append((sender, "group", call.args[0].value))
        else:
            sent.append((sender, f"direct to {call.args[0].value}", call.args[1].value))
    elif ast.unparse(call.func) == "print" and "==" in call.args[0].value:
        headings.append(call.args[0].value.strip())
same("demo lines",
     [tuple(r[:3]) for r in table("docs/tutorial.md", "Sender", "Kind")], sent)
tutorial = (ROOT / "docs/tutorial.md").read_text()
same("demo headings",
     [line for line in tutorial.splitlines() if line.startswith("== ")], headings)

project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
for script in project["scripts"]:
    for page in ("README.md", "docs/tutorial.md"):
        present("console script", script, page)

blocks = 0
for page in [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]:
    for code in re.findall(r"^```python\n(.*?)^```", page.read_text(), re.S | re.M):
        blocks += 1
        for n in ast.walk(ast.parse(code)):
            if isinstance(n, ast.ImportFrom) and n.module == "hivemind_chatroom":
                unknown = [a.name for a in n.names if a.name not in exports]
            elif isinstance(n, ast.Call) and ast.unparse(n.func) == "ChatNode":
                given = {k.arg for k in n.keywords}
                required = {k for k, v in fields.items() if v == "required"}
                unknown = sorted(given - set(fields)) + sorted(required - given)
            else:
                continue
            if unknown:
                failures.append(f"{page.name}: wrong or missing names {unknown}")
print(f"checked python blocks: {blocks}")

for failure in failures:
    print(f"FAIL {failure}")
print(f"differences: {len(failures)}")
sys.exit(1 if failures else 0)
