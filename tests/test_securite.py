from commun.utils.securite import (
    doit_etre_rehache, encapsuler_sha256_herite, est_sha256_herite, hacher_mot_de_passe, verifier_mot_de_passe,
)
import hashlib


def test_hachage_avec_sel_different_a_chaque_fois():
    a, b = hacher_mot_de_passe("secret", iterations=1000), hacher_mot_de_passe("secret", iterations=1000)
    assert a != b and a.startswith("pbkdf2_sha256$1000$")
    assert "secret" not in a


def test_verification():
    h = hacher_mot_de_passe("secret", iterations=1000)
    assert verifier_mot_de_passe("secret", h)
    assert not verifier_mot_de_passe("Secret", h)
    assert not verifier_mot_de_passe("", h)
    assert not verifier_mot_de_passe("secret", "n'importe quoi")


def test_hachage_herite_sha256_reste_verifiable_puis_a_rehacher():
    sha = hashlib.sha256(b"pass123").hexdigest()
    assert est_sha256_herite(sha) and not est_sha256_herite("admin")
    stocke = encapsuler_sha256_herite(sha)
    assert verifier_mot_de_passe("pass123", stocke) and not verifier_mot_de_passe("x", stocke)
    assert doit_etre_rehache(stocke) and not doit_etre_rehache(hacher_mot_de_passe("a", iterations=1000))
