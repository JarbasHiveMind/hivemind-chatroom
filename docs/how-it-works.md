# How a line travels

<!-- agent-hint
covers: the chat message, its encryption and routing, who trusts whom, what hivemind-core must allow, and the limits
source: hivemind_chatroom/node.py, JarbasHiveMind/hivemind-websocket-client:hivemind_bus_client/client.py, JarbasHiveMind/hivemind-websocket-client:hivemind_bus_client/protocol.py, JarbasHiveMind/hivemind-core:hivemind_core/protocol.py
generated: no
verify: python3 docs/check_examples.py
see: chatnode.md, tutorial.md
-->

This page explains what happens between `say` or `dm` on one member and `on_message` on
another member.

```mermaid
sequenceDiagram
    participant A as alice
    participant S as hivemind-core
    participant B as bob
    participant C as carol
    A->>S: PROPAGATE with an INTERCOM for bob
    S->>B: forward
    S->>C: forward
    Note over C: the address is not carol, so carol ignores it
    Note over B: decrypt, check the signature, translate, call on_message
```

## The message

A chat line is an OVOS message of type `hivemind.chatroom.say` with this data:

| Key | Value |
|---|---|
| `text` | The line |
| `from` | The name of the sender |
| `lang` | The language of the sender |

`ChatNode` sends it with `emit_intercom` of the client library. That call:

1. encrypts the message with a random AES-256-GCM key,
2. encrypts that key with the public RSA key of the recipient,
3. signs the ciphertext with the private RSA key of the sender,
4. puts this [INTERCOM](https://jarbashivemind.github.io/HiveMind-community-docs/concepts/protocol/#intercom-end-to-end-encrypted-peer-to-peer)
   in a `PROPAGATE` and sends it.

`say` makes one INTERCOM for each other member of the roster. `dm` makes one.

## Routing

hivemind-core forwards a `PROPAGATE` to its other clients, and to its own upstream server
when it has one. So the line can cross relays. Each server on the route sees the public key
of the recipient, but it cannot read the line. Only the holder of the private key of the
recipient can decrypt it.

The client of each member needs the `PROPAGATE` permission (`can_propagate`), which is on by
default. The lines are not for the server itself, so the client needs no message type in
its allowed list for them.

## Trust

A member accepts a line when its address is the public key of that member and the signature
is good. The client library checks the signature against the keys in the trust store.
`set_roster` adds the key of each other member of the roster to it, but it does not replace a
key that the store already holds for that name. See [The roster](chatnode.md#the-roster).
The library also accepts a signature of the hivemind-core that the member connects to. A
member ignores a line with the address of another member. It drops a line with a missing or
unknown signature and logs a warning. The sender gets no error in these cases.

A good signature proves that the holder of a trusted key signed the message. It does not
prove the name of the sender. `on_message` gets the name from the `from` field, and a
trusted member can write the name of another member there.

If a member gets no line, check the roster of the sender and the roster of the receiver.

## Translation

Translation happens on the member that receives the line, after decryption. The sender does
not need to know the languages of the others. The end-to-end encryption stops at the
member: with `server_translator`, the translate server gets the text of the line.

## Limits

- The package stores no messages. A member that is not connected does not get the line.
- A sender does not get its own line in `on_message`.
- A line has no room name. A `ChatNode` holds one roster.
- The package does not find members or keys. Your application gives the roster.

---
[← Use ChatNode](chatnode.md) · [Home](index.md)
