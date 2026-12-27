import type { Seance } from '../../commun/models/index.ts';
import { emploiDuTempsRepository } from '../../commun/repositories/emploi_du_temps_repository.ts';
import { referentielRepository } from '../../commun/repositories/referentiel_repository.ts';
import { tableauDeBordRepository } from '../../commun/repositories/tableau_de_bord_repository.ts';
import { utilisateurRepository } from '../../commun/repositories/utilisateur_repository.ts';

export function calcRate(present: number, late: number, absent: number): number | null {
  const total = present + late + absent;
  if (total === 0) return null;
  return Math.round(((present + late) * 1000) / total) / 10;
}

export function calcStrictRate(part: number, total: number): number | null {
  if (total === 0) return null;
  return Math.round((part * 1000) / total) / 10;
}

export function enrichSeance(s: Seance) {
  const mat = referentielRepository.trouverMatiere(s.matiere_id);
  const type = referentielRepository.trouverTypeSeance(s.type_id)?.valeur ?? 'COUR';
  const ens = utilisateurRepository.listerEnseignantsActifs().find((e) => e.id === s.enseignant_id);
  const salle = referentielRepository.trouverSalle(s.salle_id);
  const liste = emploiDuTempsRepository.trouverGroupe(s.liste_id);
  const niv = liste ? referentielRepository.trouverNiveau(liste.niveau_id)?.nom ?? '' : '';
  const spec = liste ? referentielRepository.trouverSpecialite(liste.specialite_id)?.nom ?? '' : '';
  return {
    ...s,
    matiere: mat?.nom ?? '—',
    type,
    enseignant: ens ? `${ens.prenom} ${ens.nom}` : '—',
    salle: salle?.nom ?? '—',
    groupe: liste?.nom ?? '—',
    niveau_id: liste?.niveau_id ?? null,
    niveau: niv,
    specialite: spec,
  };
}

export function obtenirTableauDeBord() {
  const now = new Date();
  const joursJs = ['Dimanche', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi'];
  const mois = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
  const jour = joursJs[now.getDay()];
  const heure = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  const dateFr = `${jour.toLowerCase()} ${String(now.getDate()).padStart(2, '0')} ${mois[now.getMonth()]} ${now.getFullYear()}`;

  const actifsEtudiants = utilisateurRepository.listerEtudiantsActifs();
  const actifsEnseignants = utilisateurRepository.listerEnseignantsActifs();
  const groupes = emploiDuTempsRepository.listerGroupes();
  const seances = emploiDuTempsRepository.listerSeances();
  const presences = tableauDeBordRepository.listerPresences();
  const rapports = tableauDeBordRepository.listerRapports();
  const notifications = tableauDeBordRepository.listerNotifications();
  const matieres = referentielRepository.listerMatieres();
  const salles = referentielRepository.listerSalles();

  const presents = presences.filter((p) => p.statut === 'present').length;
  const retards = presences.filter((p) => p.statut === 'en_retard').length;
  const absents = presences.filter((p) => p.statut === 'absent').length;
  const totalPresences = presents + retards + absents;
  const tauxPresence = calcRate(presents, retards, absents);

  const notificationsNonTraitees = notifications.filter((n) => !n.lue).length;
  const totalPv = tableauDeBordRepository.listerPv().length;

  const seancesDuJour = seances
    .filter((s) => s.jour === jour)
    .sort((a, b) => a.heure_debut.localeCompare(b.heure_debut))
    .map(enrichSeance);

  const occupeesIds = new Set(
    seances.filter((s) => s.jour === jour && s.heure_debut <= heure && heure < s.heure_fin).map((s) => s.salle_id),
  );

  const evolutionMap = new Map<string, { present: number; en_retard: number; absent: number }>();
  const rapportsMap = new Map(rapports.map((r) => [r.id, r]));
  for (const p of presences) {
    const r = rapportsMap.get(p.rapport_id);
    const dateKey = (r?.date_saisie ?? '').slice(0, 10) || 'Inconnu';
    const entry = evolutionMap.get(dateKey) ?? { present: 0, en_retard: 0, absent: 0 };
    entry[p.statut] += 1;
    evolutionMap.set(dateKey, entry);
  }
  const evolutionPresences = Array.from(evolutionMap.entries())
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([date, counts]) => {
      const total = counts.present + counts.en_retard + counts.absent;
      return {
        date: date.slice(5),
        fullDate: date,
        present: counts.present,
        en_retard: counts.en_retard,
        absent: counts.absent,
        taux: total > 0 ? Math.round(((counts.present + counts.en_retard) * 100) / total) : 0,
      };
    });

  const comparaisonGroupes = groupes.map((l) => {
    const rIds = new Set(rapports.filter((r) => r.liste_id === l.id).map((r) => r.id));
    const rows = presences.filter((p) => rIds.has(p.rapport_id));
    const pr = rows.filter((x) => x.statut === 'present').length;
    const rt = rows.filter((x) => x.statut === 'en_retard').length;
    const ab = rows.filter((x) => x.statut === 'absent').length;
    const effectif = emploiDuTempsRepository.membresIds(l.id).length;
    return {
      id: l.id,
      nom: l.nom,
      effectif,
      present: pr,
      en_retard: rt,
      absent: ab,
      taux: calcRate(pr, rt, ab) ?? 0,
    };
  });

  const statsMatieres = matieres.map((m) => {
    const rIds = new Set(rapports.filter((r) => r.matiere_id === m.id).map((r) => r.id));
    const rows = presences.filter((p) => rIds.has(p.rapport_id));
    const pr = rows.filter((x) => x.statut === 'present').length;
    const rt = rows.filter((x) => x.statut === 'en_retard').length;
    const ab = rows.filter((x) => x.statut === 'absent').length;
    return {
      id: m.id,
      nom: m.nom,
      seances: seances.filter((s) => s.matiere_id === m.id).length,
      present: pr,
      en_retard: rt,
      absent: ab,
      taux: calcRate(pr, rt, ab),
    };
  });

  const occupationSalles = salles.map((s) => {
    const sSeances = seances.filter((sc) => sc.salle_id === s.id);
    const heures = sSeances.length * 1.5;
    return {
      id: s.id,
      nom: s.nom,
      type: s.type ?? 'Non renseigné',
      seances: sSeances.length,
      heures,
      taux: Math.min(100, Math.round((heures / 36) * 100)),
      occupeeMaintenant: occupeesIds.has(s.id),
    };
  });

  const alertes = [...notifications]
    .filter((n) => !n.lue)
    .sort((a, b) => b.horodatage.localeCompare(a.horodatage))
    .slice(0, 5);

  return {
    dateFr,
    jour,
    heure,
    statistiques: {
      etudiants: actifsEtudiants.length,
      enseignants: actifsEnseignants.length,
      groupes: groupes.length,
      seances: seances.length,
      tauxPresence,
      presents,
      retards,
      absents,
      totalPresences,
      notificationsNonTraitees,
      totalPv,
    },
    evolutionPresences,
    repartitionStatuts: [
      { name: 'Présent', value: presents, color: '#16A34A' },
      { name: 'En retard', value: retards, color: '#D97706' },
      { name: 'Absent', value: absents, color: '#DC2626' },
    ],
    comparaisonGroupes,
    statsMatieres,
    occupationSalles,
    seancesDuJour,
    alertes,
  };
}
