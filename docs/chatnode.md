# Use ChatNode

<!-- agent-hint
covers: one member in its own program, the key exchange, the fields and methods of ChatNode, server_translator and the public names
source: hivemind_chatroom/node.py, hivemind_chatroom/translate.py, hivemind_chatroom/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: how-it-works.md, tutorial.md
-->

`ChatNode` is one member of a room. This page shows how to run a member in its own program
and lists the Python names of the package.

## One member

Each member needs its own client on hivemind-core. This program is `alice`. It reads the
public key of `bob` from a file:

```python
from hivemind_chatroom import ChatNode, server_translator

alice = ChatNode(
    name="alice",
    access_key="<access key>",
    password="<password>",
    host="ws://127.0.0.1",
    port=5678,
    lang="en",
    translate=server_translator("http://127.0.0.1:9686", "en"),
    on_message=lambda sender, text, src_lang: print(sender, text, flush=True),
)
alice.connect()
print(alice.public_key)  # give this key to the other members

input("Save the public key of bob in bob_public.pem, then press Enter\n")
with open("bob_public.pem") as f:
    bob_key = f.read().strip()  # a final newline breaks the address
alice.set_roster({"alice": alice.public_key, "bob": bob_key})

input("Press Enter when every member has the roster\n")
alice.say("Good morning")
alice.dm("bob", "See you")

input("Press Enter to leave\n")  # lines arrive while the program runs
alice.close()
```

For `bob`, swap the two names, read `alice_public.pem` and set the language of `bob`.

Without a translate server, remove the `translate` argument. `on_message` then gets each
line as the sender wrote it.

## The roster

The roster is a `dict` of member name to RSA public key in PEM text. hivemind-core does not
send a roster. Your application must collect the public key of each member and give it to
the others through a channel that you trust.

`set_roster` does two things. It stores the addresses that `say` and `dm` use. It also adds
the key of each other member to the trust store of this client. It does not replace a key
that the store already holds for that name. To change the key of a member, remove that name
from `trusted_keys` in the identity file, if the file has it. Then restart your program.

## Files on disk

A member keeps these files in `$XDG_CONFIG_HOME/hivemind/` (by default
`~/.config/hivemind/`):

- `_chat_<name>.json`: the identity file. The client library can write the access key and
  the password to it. Protect this file.
- `<name>.pem`: the private RSA key of the member.
- `<name>_noise.key`: the private key of the connection to hivemind-core.
- `<name>_noise_psks.json`: keys that the client library derives from the password. The
  library can write this file from the second connection. Protect it as you protect the
  password.

The public key of a member comes from `<name>.pem`. It stays the same while that file
exists.

## ChatNode fields

| Field | Default | Meaning |
|---|---|---|
| `name` | required | Name of this member in the roster |
| `access_key` | required | Access key of the client on hivemind-core |
| `password` | required | Password for that access key |
| `host` | required | Address of hivemind-core, for example `ws://127.0.0.1` |
| `port` | required | WebSocket port of hivemind-core |
| `lang` | `'en'` | Language of this member |
| `translate` | `None` | Function `(text, src_lang) -> text` for incoming lines |
| `on_message` | `None` | Function `(sender, text, src_lang)` that gets each line |
| `roster` | `{}` | Member name to public key; set it with `set_roster` |

`sender` is the `from` field of the message. `src_lang` is the `lang` field of the message.
`ChatNode` calls `translate` only when `src_lang` and `lang` are not the same text, so `en`
and `en-US` are two languages.

`ChatNode` calls `translate` and `on_message` on the thread that reads from the server. A
slow call delays the next messages.

## ChatNode methods

Call `connect` before `set_roster`, `dm`, `say` and `public_key`.

| Name | Arguments | Effect |
|---|---|---|
| `connect` | `timeout=25.0` | Connects to hivemind-core and starts to receive |
| `set_roster` | `roster` | Stores the roster and trusts the keys of the other members |
| `public_key` | none (property) | The public key of this member, in PEM text |
| `dm` | `peer, text` | Sends a line to one member of the roster |
| `say` | `text` | Sends a line to every other member of the roster |
| `close` | none | Closes the connection |

`connect` returns when the connection stays open for 1.5 seconds. It does not check that the
handshake with the server is complete. It raises `TimeoutError` when it gets no such
connection in `timeout` seconds.

`dm` raises `KeyError` for a name that is not in the roster.

## server_translator

`server_translator` returns a function for the `translate` field. The function sends one
HTTP GET request to `<base_url>/translate/<src_lang>/<target_lang>/<text>`.

| Parameter | Default | Meaning |
|---|---|---|
| `base_url` | required | Base URL of an OVOS translate server |
| `target_lang` | required | Language of the result |
| `timeout` | `30.0` | Seconds to wait for the server |

When the request fails, the function returns the original text after `[untranslated]` and
logs a warning.

The translate server gets the text of each line that it translates. Use a server that you
trust.

## Public names

| Name | What it is |
|---|---|
| `ChatNode` | One member of a room |
| `CHAT_TYPE` | The message type of a chat line, `hivemind.chatroom.say` |
| `public_key_pem` | Function that returns the public key of a private key file |
| `server_translator` | Function that makes a translator for an OVOS translate server |

---
[← Run the demo](tutorial.md) · [Home](index.md) · [Next →](how-it-works.md)
