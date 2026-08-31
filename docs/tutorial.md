# A HiveMind chatroom, and a universal translator

This walks through a small application built on HiveMind: an encrypted chatroom
whose members can each read every message in their own language. Turn on the
translation step and it becomes a universal translator — everyone speaks their
language, everyone reads theirs. Turn it off and it is a plain group chat with
direct messages.

The point of the tutorial is the shape of the thing. The whole application is a
few dozen lines, because HiveMind already provides the hard parts: authenticated
peer-to-peer delivery, encryption, and routing across a tree of nodes.

## The idea

Each participant is a HiveMind **satellite** — a node that connects to a hub. A
participant sends a line of text to one other member (a direct message) or to
everyone (group chat). The message travels as an **INTERCOM**: it is encrypted
to each recipient's public key, signed with the sender's key, and routed to the
recipient wherever it sits in the tree.

Two properties make this simple to build:

The hub does not read the message. INTERCOM is peer-to-peer — the hub only
relays it. So the hub needs no skills, no language model, no application logic.
It is a pure router. The same mesh that carries voice assistant traffic carries
the chatroom, and neither knows about the other.

The transform runs on the receiver. A member translates an incoming line into
its own language after it arrives, not before it is sent. There is no central
language authority and no shared "chatroom language" — each node reads the mesh
in its own terms. Voice is the same kind of receiver-side transform: a node that
wants speech runs the text through text-to-speech; a node that wants text does
nothing. One sender, many receivers, each rendering the message the way it wants.

Turn-taking is implicit. One member sends, the rest receive. A member is in
"transmit" when it speaks and "receive" the rest of the time. Nothing in the
protocol enforces an order, so the application decides — round-robin, push to
talk, or free-for-all.

## The pieces

A node is a thin wrapper around a HiveMind client. It needs four things to take
part:

1. **Its own identity.** A satellite has a keypair. It must know its own public
   key to recognize a message addressed to it.
2. **The roster.** To send to a peer it needs that peer's public key (the
   address). To accept a message from a peer it needs that peer's key in its
   trust store, because INTERCOM verifies the sender's signature before it
   delivers anything (HIVEMIND-CRYPTO-1 §5). An unknown signer is dropped.
3. **A send path.** `emit_intercom(message, peer_public_key)` encrypts, signs,
   and routes one line to one peer. A group send is that call once per peer.
4. **A receive path.** The decrypted line arrives on the node's internal bus.
   The node runs its transforms — translate, speak — and shows it.

`ChatNode` in this package is exactly that wrapper. The universal translator is a
`ChatNode` with a translation function attached; a plain chat client is the same
node with none.

## Trust and discovery

The one design decision worth care is how a member learns the roster: the peer
public keys it addresses and trusts.

In a real deployment the hub does this. A node announces its public key when it
connects (HELLO), and the map of who is present travels on PING. The hub knows
every member's key and can vouch for the roster it hands out. A member trusts the
hub, so it trusts the roster the hub vouches for. New members appear, leave, and
are re-keyed without anyone editing a config file.

This demo stands in for that step: every node's public key is collected after
connect and handed to each node with `set_roster`. The effect is identical — each
node ends up knowing and trusting the others — but the keys are gathered by the
demo instead of vouched for by the hub. When you move from the demo to a real
service, replace `set_roster` with the hub's roster and nothing else changes.

Skipping trust is the one thing that fails silently: a message from a peer whose
key the receiver does not hold is dropped as an unverified signature, with a
warning on the receiver and nothing at the sender. If a member never receives
anything, check the trust store first.

## Run it

You need a running hub and an OVOS translate server. The companion `hivetree`
test mesh gives you a three-tier hub in one command (a root with two relays), and
`translate.openvoiceos.pt` (or any local `ovos-translate-server`) gives you
translation.

With the hub up and three demo clients registered on it (alice under one relay,
bob and carol under the other), start the demo:

    TRANSLATE_URL=http://127.0.0.1:9689 python -m hivemind_chatroom.demo

Three members join, each in a different language. One speaks English to the
group; the others read it in Spanish and French. One speaks Spanish; the others
read it in English and French. Then one sends a direct message, and only its
recipient sees it:

    == GROUP: alice speaks English; bob/carol read it in their language ==
        [carol/fr] alice (from en): Bonjour tout le monde, la réunion commence maintenant.
        [bob/es]   alice (from en): Buenos días a todos, la reunión comienza ahora.
    == GROUP: bob speaks Spanish; alice/carol read it in theirs ==
        [alice/en] bob (from es): Perfect, let's start with the first point.
        [carol/fr] bob (from es): Très bien, commençons avec le premier point.
    == DM: carol messages bob privately (alice must NOT see it) ==
        [bob/es]   carol (from fr): Me reuniré contigo en cinco minutos.

alice, bob, and carol sit under different relays, so every line above crossed two
relay hops through the root. The hub ran no application code — it moved encrypted
bytes it could not read.

The first message between a pair of languages is slow, because the translate
server fetches that language model on first use. Warm the pairs you expect, or
accept a slow first line.

## Variations

Change where work happens and you get a family of applications, all on the same
mesh:

Translate on the receiver (this demo) keeps the mesh a dumb router and lets each
member choose its language independently. Translate on a shared service instead,
and thin members call out to it — useful when members are too small to translate
locally.

Add text-to-speech on the receiver and a member becomes a voice endpoint: it
hears the room spoken in its language. Leave it off and the member is a text
client. Both can share one room.

Address one peer for a direct message, the whole roster for a group. A room is
just a roster; several rosters are several rooms. The hub does not need to know
which is which.

## Where to look

- `hivemind_chatroom/node.py` — the `ChatNode` wrapper: connect, trust, send, receive.
- `hivemind_chatroom/translate.py` — the receiver-side translation transform.
- `hivemind_chatroom/demo.py` — the three-language script above.

---
[Home](../README.md)
