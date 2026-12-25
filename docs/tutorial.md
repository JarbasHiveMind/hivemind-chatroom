# Run the demo

<!-- agent-hint
covers: the three-language demo, its environment variables, its test members and the lines that it sends
source: hivemind_chatroom/demo.py, hivemind_chatroom/node.py, hivemind_chatroom/translate.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: chatnode.md, how-it-works.md
-->

The demo runs three members of one room in one program. Each member has a different
language and reads each line in that language.

## What you need

- The [hivetree](https://github.com/JarbasHiveMind/hivetree) test mesh. It runs a root
  hivemind-core and two relays in Docker. The demo has the test credentials and the relay
  ports of that mesh in [`demo.py`](../hivemind_chatroom/demo.py). To start the mesh, see
  [Testing Mesh](https://jarbashivemind.github.io/HiveMind-community-docs/developers/testing-mesh/).
- An [OVOS translate server](https://github.com/OpenVoiceOS/ovos-translate-server) with a
  translation plugin.
- The package, installed as the [README](../README.md#install) shows.

## Start a translate server

Use a separate environment:

```bash
uv venv translate-venv
source translate-venv/bin/activate
uv pip install --prerelease=allow ovos-translate-server ovos-translate-plugin-nllb
ovos-translate-server --tx-engine ovos-translate-plugin-nllb --port 9686
```

The command allows prereleases because the stable release of ovos-translate-server does not
start without a separate language detection plugin.

Wait until the server listens. For the server options, see
[Translate Server](https://openvoiceos.github.io/beta-technical-manual/translate-server/)
in the OpenVoiceOS manual.

## Start the demo

In a second terminal, in the `hivemind-chatroom` directory:

```bash
source .venv/bin/activate
export XDG_CONFIG_HOME="$PWD/client-config"
TRANSLATE_URL=http://127.0.0.1:9686 hivemind-chatroom-demo
```

`python -m hivemind_chatroom.demo` starts the same program.

| Variable | Default | Meaning |
|---|---|---|
| `TRANSLATE_URL` | `http://127.0.0.1:9689` | Base URL of the translate server |
| `HIVE_HOST` | `127.0.0.1` | Host of the mesh, without `ws://` |

ovos-translate-server listens on port 9686 by default. The demo uses port 9689 by default,
so set `TRANSLATE_URL`.

## The members

| Member | Language | Port | Access key |
|---|---|---|---|
| `alice` | `en` | 6701 | `sat-1a-key` |
| `bob` | `es` | 6702 | `sat-2a-key` |
| `carol` | `fr` | 6702 | `sat-2b-key` |

`alice` connects to the first relay. `bob` and `carol` connect to the second relay.

## What the demo does

1. It connects the three members.
2. It reads the public key of each member and gives the full roster to each one with
   `set_roster`. All members run in one program, so the program can read all the keys.
3. It sends these lines:

| Sender | Kind | Line |
|---|---|---|
| `alice` | group | `Good morning everyone, the meeting starts now` |
| `bob` | group | `Perfecto, empecemos con el primer punto` |
| `carol` | direct to `bob` | `Je te rejoins dans cinq minutes` |

4. It closes the three connections.

The program prints one heading before each line:

```text
== GROUP: alice speaks English; bob/carol read it in their language ==
== GROUP: bob speaks Spanish; alice/carol read it in theirs ==
== DM: carol messages bob privately (alice must NOT see it) ==
```

Under a heading, each member that receives the line prints
`[<member>/<language>] <sender> (from <language>): <text>`. The demo waits 6 seconds after
each line. A translation that takes longer prints later, possibly under the next heading.
The demo ends after the last line, so a slow translation of that line can be missing.

## When the translation fails

When the translate server does not answer, or returns an error, the line still arrives. The
member shows the original text after `[untranslated]`.

## Run the demo again

The demo keeps the identity of each member in `$XDG_CONFIG_HOME/hivemind/`. These files
hold the pinned keys of the mesh servers.

hivemind-core pins the first Noise key that it sees for each access key. The hivetree probes
use the access keys of the demo with different identities. The `hivemind-client ping` example
of the Testing Mesh page also uses one of these keys, `sat-2a-key`. If you used a probe or
that example on the same mesh, the mesh refuses the demo. Then
[reset the mesh](https://jarbashivemind.github.io/HiveMind-community-docs/developers/testing-mesh/#reset-the-mesh)
and delete the `client-config` directory.

---
[Home](index.md) · [Next →](chatnode.md)
