# hivemind-chatroom

An encrypted peer-to-peer chatroom on [HiveMind](https://github.com/JarbasHiveMind/hivemind-core),
with an optional per-member translation step — turn it on and the room becomes a
universal translator, where everyone speaks their own language and reads every
message in theirs.

Members are HiveMind satellites. A line of text travels as an **INTERCOM**:
encrypted to each recipient's public key, signed by the sender, and routed
peer-to-peer across the mesh. The hub only relays — it never reads the message
and runs no application logic, so the same mesh that carries voice-assistant
traffic carries the chatroom. Each member renders an incoming line the way it
wants: translate it, speak it, or just print it.

- **Direct message** — one recipient (`node.dm(peer, text)`).
- **Group chat** — the whole roster (`node.say(text)`).
- **Universal translator** — attach a translation transform, and each member
  reads the room in its own language.
- **Voice-optional** — a text client and a voice client share one room.

## Quickstart

Bring up a HiveMind hub (the companion `hivetree` test mesh gives you a
three-tier hub in one `docker compose up`) and point the demo at an
[OVOS translate server](https://github.com/OpenVoiceOS/ovos-translate-server):

    pip install -e .
    TRANSLATE_URL=http://127.0.0.1:9689 python -m hivemind_chatroom.demo

Three members join in English, Spanish, and French; one speaks and the others
read it in their language; then a direct message reaches only its recipient. See
[docs/tutorial.md](docs/tutorial.md) for the full walk-through and the design.

## How it fits together

    hivemind_chatroom/
      node.py        ChatNode — connect, trust, send (dm/say), receive
      translate.py   receiver-side translation via an OVOS translate server
      demo.py        the three-language demo

`ChatNode` is a thin wrapper over `hivemind-bus-client`. It needs its own public
key (to recognize messages addressed to it) and the roster of peer public keys
(to address and to trust — INTERCOM drops an unverified sender). In production
the hub vouches for the roster it learned from HELLO/PING; the demo provisions
the same facts directly.

## Related

- [hivemind-core](https://github.com/JarbasHiveMind/hivemind-core) — the hub and protocol.
- [hivemind-bus-client](https://github.com/JarbasHiveMind/hivemind-bus-client) — the satellite client this builds on.
- [ovos-translate-server](https://github.com/OpenVoiceOS/ovos-translate-server) — the translation backend.

## License

Apache-2.0.
