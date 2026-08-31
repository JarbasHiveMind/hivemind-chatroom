"""Incoming-text translation for a chatroom node.

The transform is deliberately small and swappable: a node is handed a callable
``(text, src_lang) -> text`` and does not care how it works. This one calls an
OVOS translate server (``ovos-translate-server`` / the linguonnx plugin), which
exposes ``/translate/{src}/{tgt}/{utterance}``. Point it at any deployment —
``https://translate.openvoiceos.pt`` or a local container.

Translation runs on the receiver, so the mesh stays a dumb router and each node
reads every message in its own language with no central language authority.
"""
from __future__ import annotations

from typing import Callable
from urllib.parse import quote
from urllib.request import urlopen

from ovos_utils.log import LOG


def server_translator(base_url: str, target_lang: str,
                      timeout: float = 30.0) -> Callable[[str, str], str]:
    """A translator that renders text into *target_lang* via an OVOS translate
    server at *base_url*. On any failure it returns the original text, tagged,
    so a chatroom never goes silent because translation is down."""
    base = base_url.rstrip("/")

    def translate(text: str, src_lang: str) -> str:
        try:
            url = f"{base}/translate/{src_lang}/{target_lang}/{quote(text)}"
            with urlopen(url, timeout=timeout) as r:
                out = r.read().decode("utf-8").strip()
            # the server returns a JSON string ("...") — strip the quotes
            if len(out) >= 2 and out[0] == out[-1] == '"':
                out = out[1:-1]
            return out or text
        except Exception as e:  # noqa: BLE001
            LOG.warning(f"translate failed ({src_lang}->{target_lang}): {e}")
            return f"[untranslated] {text}"

    return translate
