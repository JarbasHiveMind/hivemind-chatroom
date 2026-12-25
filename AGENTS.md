# hivemind-chatroom

A Python library and demo for end-to-end encrypted text chat between HiveMind satellites,
with optional translation on the receiver. The server is hivemind-core.

## Map

| Path | Content |
|---|---|
| `hivemind_chatroom/node.py` | `ChatNode`, `CHAT_TYPE`, `public_key_pem` |
| `hivemind_chatroom/translate.py` | `server_translator` |
| `hivemind_chatroom/demo.py` | The `hivemind-chatroom-demo` program |
| `hivemind_chatroom/__init__.py` | The public names (`__all__`) |
| `hivemind_chatroom/version.py` | The version; do not edit it by hand |
| `pyproject.toml` | Dependencies and the console script |
| `docs/` | The user pages; `docs/index.md` gives the reading order |
| `docs/check_examples.py` | Compares the tables and examples in the pages with the source |

## Commands

The repository has no tests. The workflow `.github/workflows/docs.yml` runs `docs/check_examples.py` on each pull request and push to `dev`.

Install for development:

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e .
```

Check the docs against the source (standard library only):

```bash
python3 docs/check_examples.py
```

## Rules

- When you change a field, a method, a default, an environment variable, a demo member or a
  public name, change the table in `docs/` also. `docs/check_examples.py` fails when they
  differ.
- The PyPI project `hivemind-chatroom` is a different program. Do not write that this
  package installs from PyPI.
- The server is hivemind-core. A device is a satellite or a client. The network is a mesh.
- An access key is an identifier. A password is a secret.
- hivemind-core does not send a roster of public keys. Do not write that it does.
- `docs/tutorial.md` has links from the HiveMind community docs. Keep its path.
