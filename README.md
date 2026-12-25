# hivemind-chatroom

<!-- agent-hint
covers: what the package does, how to install it, a two-member chat, links to the pages in docs/
source: hivemind_chatroom/node.py, hivemind_chatroom/translate.py, hivemind_chatroom/demo.py, hivemind_chatroom/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This package is an end-to-end encrypted text chat on
[HiveMind](https://github.com/JarbasHiveMind/hivemind-core). Each member of the room is a
satellite. The server is hivemind-core. It forwards each line, but it cannot read the text.

- A direct message goes to one member: `node.dm(name, text)`.
- A group message goes to every other member of the roster: `node.say(text)`.
- Each member can translate the lines that it receives into its own language, through an
  [OVOS translate server](https://github.com/OpenVoiceOS/ovos-translate-server).
- Your code gets each line in a callback. It can print the line, or give it to a speech
  engine. The package has no speech code.

## Install

Install the package from this repository. The `hivemind-chatroom` package on PyPI is a
different program, and it does not contain `ChatNode`.

```bash
git clone https://github.com/JarbasHiveMind/hivemind-chatroom
cd hivemind-chatroom
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
```

The command allows prereleases because the dependencies name alpha versions of the
HiveMind and OpenVoiceOS client libraries.

## Quickstart

You need a running hivemind-core. See the
[hivemind-core quickstart](https://github.com/JarbasHiveMind/hivemind-core#quickstart).
Add one client for each member on the server:

```bash
hivemind-core add-client --name alice
hivemind-core add-client --name bob
```

Each command prints an access key and a password. Put them in this program, and save it as
`chat.py`:

```python
import time

from hivemind_chatroom import ChatNode


def show(sender, text, lang):
    print(f"{sender} ({lang}): {text}", flush=True)


alice = ChatNode(name="alice", access_key="<alice access key>",
                 password="<alice password>", host="ws://127.0.0.1",
                 port=5678, on_message=show)
bob = ChatNode(name="bob", access_key="<bob access key>",
               password="<bob password>", host="ws://127.0.0.1",
               port=5678, on_message=show)

alice.connect()
bob.connect()
roster = {"alice": alice.public_key, "bob": bob.public_key}
alice.set_roster(roster)
bob.set_roster(roster)

alice.say("Good morning")
bob.dm("alice", "Good morning, alice")
time.sleep(5)  # lines arrive while the program runs

alice.close()
bob.close()
```

```bash
python chat.py
```

The member that receives a line prints it.

## Demo

`hivemind-chatroom-demo` runs three members in English, Spanish and French. It needs the
[hivetree](https://github.com/JarbasHiveMind/hivetree) test mesh and a translate server.
See [Run the demo](docs/tutorial.md).

## Documentation

| Page | What you get there |
|---|---|
| [Run the demo](docs/tutorial.md) | The three-language demo, its settings and its test members |
| [Use ChatNode](docs/chatnode.md) | A member in its own program, the key exchange and the Python reference |
| [How a line travels](docs/how-it-works.md) | The message, the encryption, the trust rules and the limits |
| [HiveMind community docs: Chatroom and Universal Translator](https://jarbashivemind.github.io/HiveMind-community-docs/integrations/chatroom/) | How the chatroom fits into HiveMind |

## Related

- [hivemind-core](https://github.com/JarbasHiveMind/hivemind-core): the server.
- [hivemind-websocket-client](https://github.com/JarbasHiveMind/hivemind-websocket-client):
  the client library (`hivemind-bus-client`) that this package uses.
- [ovos-translate-server](https://github.com/OpenVoiceOS/ovos-translate-server): the
  translation service.

## License

Apache-2.0. See [LICENSE](LICENSE).
