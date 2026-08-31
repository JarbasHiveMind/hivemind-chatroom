"""A HiveMind chatroom node — a satellite that talks to its peers over INTERCOM.

A message a node sends is hybrid-encrypted to each recipient's public key,
signed with the sender's key, and routed peer-to-peer across the mesh. The hub
never reads it — it only relays — so the running agent behind the hub does not
matter. Two send modes:

* **DM** — one recipient (a single INTERCOM to that peer's public key).
* **GROUP** — every peer in the roster (one INTERCOM each).

On receipt, a node runs its configured transforms on the text before it shows
it: optional translation into the node's own language, optional text-to-speech.
Turn-taking falls out of the modes — one node speaks, the rest listen.

The universal translator is this node with translation turned on: everyone
sends in their own language, everyone reads in theirs.

Trust and addressing: INTERCOM verifies the sender's signature against the
recipient's trusted keys (CRYPTO-1 §5), and a node recognises a message
addressed to it by its own public key. Both come from discovery in a real
deployment — the hub vouches for the roster it learned from HELLO/PING. This
demo provisions the same facts from a shared roster directory (see roster.py).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Dict, Optional

from Cryptodome.PublicKey import RSA
from json_database import JsonConfigXDG
from ovos_bus_client.message import Message

from hivemind_bus_client.client import HiveMessageBusClient
from hivemind_bus_client.identity import NodeIdentity
from hivemind_bus_client.message import HiveMessage, HiveMessageType

#: the OVOS message type a chatroom line travels as, inside the INTERCOM envelope
CHAT_TYPE = "hivemind.chatroom.say"


def public_key_pem(private_key_path: str) -> str:
    """The RSA public key (PEM) for a private key file."""
    with open(private_key_path) as f:
        return RSA.import_key(f.read()).publickey().export_key().decode()


@dataclass
class ChatNode:
    """One participant in the chatroom.

    Args:
        name: this node's roster name (also its client access-key name).
        access_key: HiveMind access key registered on the hub.
        password: HiveMind password for that key.
        host: hub websocket host, e.g. ``ws://127.0.0.1``.
        port: hub websocket port.
        lang: this node's language (BCP-47), the target for incoming translation.
        translate: an incoming-text transform ``(text, src_lang) -> text``; None
            leaves text untouched. See translate.py for one backed by a server.
        on_message: called with the final ``(sender, text, lang)`` per received
            line — the place to print, log, or speak it.
    """
    name: str
    access_key: str
    password: str
    host: str
    port: int
    lang: str = "en"
    translate: Optional[Callable[[str, str], str]] = None
    on_message: Optional[Callable[[str, str, str], None]] = None

    roster: Dict[str, str] = field(default_factory=dict)  # name -> public key PEM
    _client: HiveMessageBusClient = field(default=None, init=False, repr=False)

    def connect(self, timeout: float = 25.0) -> None:
        cfg = JsonConfigXDG(f"_chat_{self.name}", subfolder="hivemind")
        ident = NodeIdentity(cfg)
        ident.name = self.name
        ident.access_key = self.access_key
        ident.password = self.password
        ident.site_id = f"{self.name}-site"
        self._client = HiveMessageBusClient(
            key=self.access_key, password=self.password, host=self.host,
            port=self.port, self_signed=True, useragent=self.name, identity=ident)
        # bind our own internal bus so decrypted INTERCOM payloads surface where
        # we can handle them
        import threading
        threading.Thread(
            target=lambda: self._client.connect(bus=self._client.internal_bus,
                                                 site_id=f"{self.name}-site"),
            daemon=True).start()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self._client.connected_event.is_set():
                time.sleep(1.5)
                if self._client.connected_event.is_set():
                    break
            time.sleep(0.3)
        else:
            raise TimeoutError(f"{self.name}: no stable connection to the hub")

        # a node must know its own public key to recognise messages addressed
        # to it; peer trust is applied later via set_roster once every peer's
        # key is known (keys are generated on connect)
        self._client.identity.public_key = public_key_pem(ident.private_key)
        self._client.internal_bus.on(CHAT_TYPE, self._on_chat)

    def set_roster(self, roster: Dict[str, str]) -> None:
        """Learn the roster (name -> public key) for addressing, and trust every
        peer's signing key (CRYPTO-1 §5). In production the hub vouches for this
        set from what it learned via HELLO/PING; here it is passed in."""
        self.roster = dict(roster)
        for peer, pub in self.roster.items():
            if peer != self.name:
                self._client.identity.add_trusted_key(peer, pub)

    @property
    def public_key(self) -> str:
        return public_key_pem(self._client.identity.private_key)

    def _on_chat(self, message: Message) -> None:
        text = message.data.get("text", "")
        sender = message.data.get("from", "?")
        src = message.data.get("lang", "und")
        if self.translate and src != self.lang:
            text = self.translate(text, src)
        if self.on_message:
            self.on_message(sender, text, src)

    def _envelope(self, text: str) -> HiveMessage:
        return HiveMessage(HiveMessageType.BUS,
                           payload=Message(CHAT_TYPE, {"text": text,
                                                       "from": self.name,
                                                       "lang": self.lang}))

    def dm(self, peer: str, text: str) -> None:
        """Send *text* to one peer (a targeted, encrypted INTERCOM)."""
        self._client.emit_intercom(self._envelope(text), self.roster[peer])

    def say(self, text: str) -> None:
        """Send *text* to everyone in the roster (group chat)."""
        for peer, pub in self.roster.items():
            if peer != self.name:
                self._client.emit_intercom(self._envelope(text), pub)

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:
                pass
