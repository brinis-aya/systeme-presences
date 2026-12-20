"""Hachage et vérification des mots de passe (bibliothèque standard uniquement).

Formats stockés dans la colonne `mot_de_passe` :
  pbkdf2_sha256$<itérations>$<sel hex>$<hash hex>   format actuel (sel propre à chaque compte)
  legacy_sha256$<hash hex>                          SHA-256 sans sel hérité de la version Java ;
                                                    remplacé par le format actuel à la première
                                                    connexion réussie (voir doit_etre_rehache).
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets

ITERATIONS = 600_000
PREFIXE_PBKDF2 = "pbkdf2_sha256"
PREFIXE_LEGACY = "legacy_sha256"
_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")


def hacher_mot_de_passe(mot_de_passe: str, *, iterations: int = ITERATIONS) -> str:
    sel = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode("utf-8"), bytes.fromhex(sel), iterations)
    return f"{PREFIXE_PBKDF2}${iterations}${sel}${h.hex()}"


def est_sha256_herite(valeur: str) -> bool:
    """Vrai si la valeur ressemble à un SHA-256 hexadécimal produit par l'ancienne version Java."""
    return bool(_SHA256_HEX.match(valeur or ""))


def encapsuler_sha256_herite(sha256_hex: str) -> str:
    return f"{PREFIXE_LEGACY}${sha256_hex}"


def verifier_mot_de_passe(mot_de_passe: str, stocke: str) -> bool:
    if not mot_de_passe or not stocke:
        return False
    if stocke.startswith(PREFIXE_PBKDF2 + "$"):
        try:
            _, iterations, sel, attendu = stocke.split("$")
            h = hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode("utf-8"), bytes.fromhex(sel), int(iterations))
        except ValueError:
            return False
        return hmac.compare_digest(h.hex(), attendu)
    if stocke.startswith(PREFIXE_LEGACY + "$"):
        calcule = hashlib.sha256(mot_de_passe.encode("utf-8")).hexdigest()
        return hmac.compare_digest(calcule, stocke.split("$", 1)[1])
    return False


def doit_etre_rehache(stocke: str) -> bool:
    """Les hachages hérités sont à convertir après une connexion réussie."""
    return stocke.startswith(PREFIXE_LEGACY + "$")
