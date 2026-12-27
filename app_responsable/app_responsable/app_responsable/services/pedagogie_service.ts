import { emploiDuTempsRepository } from '../../commun/repositories/emploi_du_temps_repository.ts';
import { referentielRepository } from '../../commun/repositories/referentiel_repository.ts';
import { tableauDeBordRepository } from '../../commun/repositories/tableau_de_bord_repository.ts';
import { utilisateurRepository } from '../../commun/repositories/utilisateur_repository.ts';
import { normaliserTexte } from '../../commun/utils/securite.ts';
import { calcRate, enrichSeance } from './tableau_de_bord_service.ts';

export function listerEtudiantsStats(qRaw: string) {
  const q = normaliserTexte(qRaw);
  const presences = tableauDeBordRepository.listerPresences();
  const rapportsMap = new Map(tableauDeBordRepository.listerRapports().map((r) => [r.id, r]));

  return utilisateurRepository
    .listerEtudiantsActifs()
    .filter((e) => !q || normaliserTexte(`${e.matricule} ${e.nom} ${e.prenom}`).includes(q))
    .map((e) => {
      const rows = presences.filter((p) => p.etudiant_id === e.id);
      const presents = rows.filter((p) => p.statut === 'present').length;
      const retards = rows.filter((p) => p.statut === 'en_retard').length;
      const absents = rows.filter((p) => p.statut === 'absent').length;
      const groupes = emploiDuTempsRepository
        .listerAssociations()
        .filter((le) => le.etudiant_id === e.id)
        .map((le) => emploiDuTempsRepository.trouverGroupe(le.liste_id)?.nom)
        .filter(Boolean) as string[];
      const historique = rows
        .map((p) => {
          const r = rapportsMap.get(p.rapport_id);
          const mat = r ? referentielRepository.trouverMatiere(r.matiere_id)?.nom ?? '—' : '—';
          return { date: (r?.date_saisie ?? '').slice(0, 10), matiere: mat, statut: p.statut };
        })
        .sort((a, b) => b.date.localeCompare(a.date));

      return {
        id: e.id,
        matricule: e.matricule,
        nom: e.nom,
        prenom: e.prenom,
        niveau: referentielRepository.trouverNiveau(e.niveau_id)?.nom ?? '',
        specialite: referentielRepository.trouverSpecialite(e.specialite_id)?.nom ?? '',
        groupes,
        presents,
        retards,
        absents,
        taux: calcRate(presents, retards, absents),
        historique,
      };
    });
}

export function listerEnseignantsCharge(qRaw: string) {
  const q = normaliserTexte(qRaw);
  const seances = emploiDuTempsRepository.listerSeances();
  const notifications = tableauDeBordRepository.listerNotifications();

  return utilisateurRepository
    .listerEnseignantsActifs()
    .filter((e) => !q || normaliserTexte(`${e.nom} ${e.prenom} ${e.email}`).includes(q))
    .map((e) => {
      const sList = seances.filter((s) => s.enseignant_id === e.id);
      const matieres = Array.from(
        new Set(sList.map((s) => referentielRepository.trouverMatiere(s.matiere_id)?.nom).filter(Boolean)),
      ) as string[];
      const absencesNotifiees = notifications.filter(
        (n) => n.type === 'enseignant_absent' && normaliserTexte(n.enseignant) === normaliserTexte(`${e.prenom} ${e.nom}`),
      ).length;
      return {
        id: e.id,
        nom: e.nom,
        prenom: e.prenom,
        email: e.email,
        username: e.username,
        seances: sList.length,
        heuresSemaine: sList.length * 1.5,
        matieres,
        absencesNotifiees,
      };
    });
}

export function listerSallesOccupation(qRaw: string) {
  const now = new Date();
  const joursJs = ['Dimanche', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi'];
  const jour = joursJs[now.getDay()];
  const heure = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  const q = normaliserTexte(qRaw);
  const seances = emploiDuTempsRepository.listerSeances();

  return referentielRepository
    .listerSalles()
    .filter((s) => !q || normaliserTexte(`${s.nom} ${s.type ?? ''}`).includes(q))
    .map((s) => {
      const sList = seances.filter((sc) => sc.salle_id === s.id);
      const active = sList.find((sc) => sc.jour === jour && sc.heure_debut <= heure && heure < sc.heure_fin);
      const heures = sList.length * 1.5;
      return {
        id: s.id,
        nom: s.nom,
        type: s.type ?? 'Non renseigné',
        capacite: s.capacite ?? 0,
        seances: sList.length,
        heuresSemaine: heures,
        tauxOccupation: Math.min(100, Math.round((heures / 36) * 100)),
        statut: active ? 'Occupée' : 'Libre',
        coursActuel: active ? enrichSeance(active).matiere : null,
      };
    });
}

export function listerGroupesComplets() {
  const rapports = tableauDeBordRepository.listerRapports();
  const presences = tableauDeBordRepository.listerPresences();
  const seances = emploiDuTempsRepository.listerSeances();
  const etudiants = utilisateurRepository.listerEtudiantsActifs();

  return emploiDuTempsRepository.listerGroupes().map((l) => {
    const membreIds = emploiDuTempsRepository.membresIds(l.id);
    const membres = etudiants
      .filter((e) => membreIds.includes(e.id))
      .map((e) => ({ id: e.id, matricule: e.matricule, nom: e.nom, prenom: e.prenom }));
    const rIds = new Set(rapports.filter((r) => r.liste_id === l.id).map((r) => r.id));
    const pRows = presences.filter((p) => rIds.has(p.rapport_id));
    const pr = pRows.filter((p) => p.statut === 'present').length;
    const rt = pRows.filter((p) => p.statut === 'en_retard').length;
    const ab = pRows.filter((p) => p.statut === 'absent').length;
    return {
      id: l.id,
      nom: l.nom,
      niveau_id: l.niveau_id,
      specialite_id: l.specialite_id,
      niveau: referentielRepository.trouverNiveau(l.niveau_id)?.nom ?? '',
      specialite: referentielRepository.trouverSpecialite(l.specialite_id)?.nom ?? '',
      effectif: membres.length,
      membres,
      seances: seances.filter((s) => s.liste_id === l.id).length,
      presents: pr,
      retards: rt,
      absents: ab,
      tauxPresence: calcRate(pr, rt, ab),
    };
  });
}
