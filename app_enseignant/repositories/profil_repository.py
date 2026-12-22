"""Lecture du profil de l'enseignant."""
from commun.database.connexion import connecter


class ProfilRepository:
    def __init__(self, fabrique_connexion=connecter):
        self._connecter = fabrique_connexion

    def obtenir_profil(self, id_enseignant):
        cx = self._connecter()
        try:
            ligne = cx.execute(
                """SELECT p.nom, p.prenom, p.email, p.telephone, e.grade,
                          (SELECT COUNT(*) FROM seance s
                           WHERE s.idenseignant = e.idpersonne
                             AND s.etat = 'ENSEIGNANT_ABSENT') AS seances_absent
                   FROM enseignant e JOIN personne p ON p.idpersonne = e.idpersonne
                   WHERE e.idpersonne = ?""", (id_enseignant,),
            ).fetchone()
            return dict(ligne) if ligne else None
        finally:
            cx.close()
