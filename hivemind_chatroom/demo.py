"""Live demo: a three-language HiveMind chatroom over the test mesh.

Three nodes join through the hub, each in its own language. One speaks; the
others receive the encrypted line, translate it into their language on the way
in, and print it. Then a direct message reaches only its recipient.

Point it at a running hub (the hivetree test mesh: alice under r1 on :6701,
bob and carol under r2 on :6702) and an OVOS translate server.

    python -m hivemind_chatroom.demo
"""
from __future__ import annotations

import os
import time

from hivemind_chatroom.node import ChatNode
from hivemind_chatroom.translate import server_translator

TRANSLATE_URL = os.environ.get("TRANSLATE_URL", "http://127.0.0.1:9689")
HOST = os.environ.get("HIVE_HOST", "127.0.0.1")

# (name, lang, access_key, password, port) — the fixed hivetree demo clients
PARTICIPANTS = [
    ("alice", "en", "sat-1a-key", "sat-1a-pw-2931ca92abfcaf59", 6701),
    ("bob",   "es", "sat-2a-key", "sat-2a-pw-30a850b45e3f582a", 6702),
    ("carol", "fr", "sat-2b-key", "sat-2b-pw-5e9bfcc9c529b6e3", 6702),
]


def _printer(node_name, lang):
    def show(sender, text, src_lang):
        tag = "" if src_lang == lang else f" (from {src_lang})"
        print(f"    [{node_name}/{lang}] {sender}{tag}: {text}", flush=True)
    return show


def main() -> None:
    nodes = {}
    for name, lang, key, pw, port in PARTICIPANTS:
        n = ChatNode(name=name, access_key=key, password=pw,
                     host=f"ws://{HOST}", port=port, lang=lang,
                     translate=server_translator(TRANSLATE_URL, lang),
                     on_message=_printer(name, lang))
        print(f"connecting {name} ({lang}) on :{port} ...", flush=True)
        n.connect()
        nodes[name] = n

    roster = {name: n.public_key for name, n in nodes.items()}
    for n in nodes.values():
        n.set_roster(roster)
    time.sleep(1)

    print("\n== GROUP: alice speaks English; bob/carol read it in their language ==",
          flush=True)
    nodes["alice"].say("Good morning everyone, the meeting starts now")
    time.sleep(6)

    print("\n== GROUP: bob speaks Spanish; alice/carol read it in theirs ==",
          flush=True)
    nodes["bob"].say("Perfecto, empecemos con el primer punto")
    time.sleep(6)

    print("\n== DM: carol messages bob privately (alice must NOT see it) ==",
          flush=True)
    nodes["carol"].dm("bob", "Je te rejoins dans cinq minutes")
    time.sleep(6)

    for n in nodes.values():
        n.close()
    print("\ndone.", flush=True)


if __name__ == "__main__":
    main()
