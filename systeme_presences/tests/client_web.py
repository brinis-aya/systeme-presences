"""Client WebSocket minimal qui imite un navigateur Flet (protocole 1.1.x) pour les tests de bout en bout."""
import asyncio
import json

import msgpack
import websockets
from flet.messaging.protocol import decode_ext_from_msgpack

def pack(action, body): return b"\x00" + msgpack.packb([action, body])

def noeuds(o, out):
    if isinstance(o, dict):
        if "_c" in o and "_i" in o: out.append(o)
        for v in o.values(): noeuds(v, out)
    elif isinstance(o, list):
        for v in o: noeuds(v, out)
    return out

def textes(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and k in ("value", "label", "hint_text"): out.append(v)
            textes(v, out)
    elif isinstance(o, list):
        for v in o: textes(v, out)
    return out

class Client:
    def __init__(self, ws): self.ws, self.noeuds, self.vus = ws, {}, []
    async def lire(self, duree):
        """Lit tous les messages reçus pendant `duree` secondes ; retourne les textes nouvellement apparus."""
        nouveaux, fin = [], asyncio.get_event_loop().time() + duree
        while True:
            reste = fin - asyncio.get_event_loop().time()
            if reste <= 0: break
            try: brut = await asyncio.wait_for(self.ws.recv(), reste)
            except asyncio.TimeoutError: break
            if brut[:1] != b"\x00": continue
            action, body = msgpack.unpackb(brut[1:], ext_hook=decode_ext_from_msgpack, raw=False, strict_map_key=False)
            for n in noeuds(body, []): self.noeuds[n["_i"]] = {**self.noeuds.get(n["_i"], {}), **n}
            nouveaux += textes(body, [])
        return nouveaux
    def trouver(self, classe, contient=None):
        res = []
        for i, n in self.noeuds.items():
            if n.get("_c") == classe: res.append(i)
        return res
    def bouton(self, libelle):
        for i in self.trouver("Button"):
            if libelle in json.dumps(self.noeuds[i], ensure_ascii=False) or self._enfant_texte(i, libelle): return i
    def _enfant_texte(self, i, libelle):
        c = self.noeuds[i].get("content")
        cid = c.get("_i") if isinstance(c, dict) else c
        return cid in self.noeuds and self.noeuds[cid].get("value") == libelle
    def par_cle(self, cle):
        """Identifiant du nœud portant cette clé (le plus récent si l'élément a été reconstruit)."""
        ids = [i for i, n in self.noeuds.items() if n.get("key") == cle]
        return max(ids) if ids else None

    async def clic(self, i): await self.ws.send(pack(3, {"target": i, "name": "click", "data": ""}))
    async def saisir(self, i, v): await self.ws.send(pack(4, {"id": i, "props": {"value": v}}))


PAGE = {"route": "/", "width": 1280, "height": 800, "platform": "linux", "platform_brightness": "light",
        "media": {k: {"left": 0, "top": 0, "right": 0, "bottom": 0} for k in ("padding", "view_padding", "view_insets")},
        "pwa": False, "web": True, "debug": False, "test": False, "multi_view": False, "wasm": False, "pyodide": False}


async def ouvrir(port, largeur=1280):
    ws = await websockets.connect(f"ws://127.0.0.1:{port}/ws", max_size=None)
    client = Client(ws)
    await ws.send(pack(1, {"session_id": "", "page_name": "", "page": {**PAGE, "width": largeur}}))
    return client
