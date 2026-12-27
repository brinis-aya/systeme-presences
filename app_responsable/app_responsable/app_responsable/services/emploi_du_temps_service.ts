import type { ComptePublic, JourCours, Seance } from '../../commun/models/index.ts';
import { emploiDuTempsRepository } from '../../commun/repositories/emploi_du_temps_repository.ts';
import { referentielRepository } from '../../commun/repositories/referentiel_repository.ts';
import { tableauDeBordRepository } from '../../commun/repositories/tableau_de_bord_repository.ts';
import { utilisateurRepository } from '../../commun/repositories/utilisateur_repository.ts';
import { JOURS_DE_COURS, normaliserTexte } from '../../commun/utils/securite.ts';
import { enrichSeance } from './tableau_de_bord_service.ts';

const TYPES_ALIAS: Record<string, string> = {
  cours: 'COUR',
  cour: 'COUR',
  c: 'COUR',
  td: 'TD',
  tp: 'TP',
};

function isValidTime(t: string): boolean {
  return /^([01]\d|2[0-3]):[0-5]\d$/.test(t);
}

function normalizeTime(raw: string): string | null {
  const m = raw.trim().match(/^(\d{1,2})\s*[:hH]\s*(\d{2})?(?::\d{2})?$/);
  if (!m) return null;
  const h = Number(m[1]);
  const mn = Number(m[2] ?? 0);
  if (h < 0 || h > 23 || mn < 0 || mn > 59) return null;
  return `${String(h).padStart(2, '0')}:${String(mn).padStart(2, '0')}`;
}

function chevauchent(
  a: { jour: string; heure_debut: string; heure_fin: string },
  b: { jour: string; heure_debut: string; heure_fin: string },
): boolean {
  return a.jour === b.jour && a.heure_debut < b.heure_fin && b.heure_debut < a.heure_fin;
}

export function trouverConflitSeance(candidate: Omit<Seance, 'id'>, excludeId?: number): string | null {
  for (const existing of emploiDuTempsRepository.listerSeances()) {
    if (excludeId !== undefined && existing.id === excludeId) continue;
    if (!chevauchent(candidate, existing)) continue;
    const mat = referentielRepository.trouverMatiere(existing.matiere_id)?.nom ?? '—';
    const range = `${existing.jour} ${existing.heure_debut}–${existing.heure_fin}`;
    if (existing.salle_id === candidate.salle_id) {
      const salle = referentielRepository.trouverSalle(existing.salle_id)?.nom ?? '—';
      return `Conflit de salle : la salle « ${salle} » est déjà occupée (${mat}, ${range}).`;
    }
    if (existing.enseignant_id === candidate.enseignant_id) {
      const ens = utilisateurRepository.listerEnseignantsActifs().find((e) => e.id === existing.enseignant_id);
      return `Conflit d'enseignant : ${ens ? `${ens.prenom} ${ens.nom}` : 'cet enseignant'} enseigne déjà (${mat}, ${range}).`;
    }
    if (existing.liste_id === candidate.liste_id) {
      const grp = emploiDuTempsRepository.trouverGroupe(existing.liste_id)?.nom ?? '—';
      return `Conflit de groupe : le groupe « ${grp} » a déjà séance (${mat}, ${range}).`;
    }
  }
  return null;
}

export function listerSeancesFiltrees(filters: {
  matId: number | null;
  grpId: number | null;
  nivId: number | null;
  ensId: number | null;
  salleId: number | null;
}) {
  const list = emploiDuTempsRepository
    .listerSeances()
    .map(enrichSeance)
    .filter((s) => {
      if (filters.matId && s.matiere_id !== filters.matId) return false;
      if (filters.grpId && s.liste_id !== filters.grpId) return false;
      if (filters.nivId && s.niveau_id !== filters.nivId) return false;
      if (filters.ensId && s.enseignant_id !== filters.ensId) return false;
      if (filters.salleId && s.salle_id !== filters.salleId) return false;
      return true;
    })
    .sort((a, b) => {
      const d = JOURS_DE_COURS.indexOf(a.jour) - JOURS_DE_COURS.indexOf(b.jour);
      return d !== 0 ? d : a.heure_debut.localeCompare(b.heure_debut);
    });

  const raw = emploiDuTempsRepository.listerSeances();
  const conflicts: Array<{ a: number; b: number; reason: string }> = [];
  for (let i = 0; i < raw.length; i++) {
    for (let j = i + 1; j < raw.length; j++) {
      const a = raw[i];
      const b = raw[j];
      if (!chevauchent(a, b)) continue;
      if (a.salle_id === b.salle_id) conflicts.push({ a: a.id, b: b.id, reason: 'Conflit de salle' });
      else if (a.enseignant_id === b.enseignant_id) conflicts.push({ a: a.id, b: b.id, reason: "Conflit d'enseignant" });
      else if (a.liste_id === b.liste_id) conflicts.push({ a: a.id, b: b.id, reason: 'Conflit de groupe' });
    }
  }
  return { seances: list, conflicts };
}

export function validerPayloadSeance(body: Record<string, unknown>, excludeId?: number) {
  const jour = String(body.jour ?? '') as JourCours;
  const heure_debut = String(body.heure_debut ?? '').trim();
  const heure_fin = String(body.heure_fin ?? '').trim();
  const enseignant_id = Number(body.enseignant_id);
  const matiere_id = Number(body.matiere_id);
  const salle_id = Number(body.salle_id);
  const type_id = Number(body.type_id);
  const liste_id = Number(body.liste_id);

  if (!JOURS_DE_COURS.includes(jour) || !heure_debut || !heure_fin || !enseignant_id || !matiere_id || !salle_id || !type_id || !liste_id) {
    return { error: 'Tous les champs de la séance sont obligatoires.' };
  }
  if (!isValidTime(heure_debut) || !isValidTime(heure_fin) || heure_debut >= heure_fin) {
    return { error: "Créneau horaire invalide : l'heure de début doit précéder l'heure de fin (format HH:MM)." };
  }
  const candidate = { jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id, type_id, liste_id };
  const conflict = trouverConflitSeance(candidate, excludeId);
  if (conflict) return { error: conflict };
  return { candidate };
}

export function importerSeances(compte: ComptePublic, lignes: Array<Record<string, string>>) {
  let added = 0;
  const erreurs: string[] = [];

  lignes.forEach((raw, idx) => {
    const lineNum = idx + 2;
    const jourRaw = normaliserTexte(raw.jour);
    const jour = JOURS_DE_COURS.find((j) => normaliserTexte(j) === jourRaw);
    const debut = normalizeTime(raw.heure_debut ?? '');
    const fin = normalizeTime(raw.heure_fin ?? '');
    const mat = referentielRepository.listerMatieres().find((m) => normaliserTexte(m.nom) === normaliserTexte(raw.matiere));
    const typeVal = TYPES_ALIAS[normaliserTexte(raw.type)] ?? raw.type;
    const type = referentielRepository.listerTypesSeance().find((t) => normaliserTexte(t.valeur) === normaliserTexte(typeVal));
    const ens = utilisateurRepository.listerEnseignantsActifs().find(
      (e) =>
        normaliserTexte(e.username) === normaliserTexte(raw.enseignant) ||
        normaliserTexte(e.email) === normaliserTexte(raw.enseignant) ||
        normaliserTexte(`${e.prenom} ${e.nom}`) === normaliserTexte(raw.enseignant),
    );
    const salle = referentielRepository.listerSalles().find((s) => normaliserTexte(s.nom) === normaliserTexte(raw.salle));
    const grp = emploiDuTempsRepository.listerGroupes().find((l) => normaliserTexte(l.nom) === normaliserTexte(raw.groupe));

    if (!jour || !debut || !fin || !mat || !type || !ens || !salle || !grp) {
      erreurs.push(`Ligne ${lineNum} : référence manquante ou invalide.`);
      return;
    }
    if (debut >= fin) {
      erreurs.push(`Ligne ${lineNum} : heure de début (${debut}) >= heure de fin (${fin}).`);
      return;
    }
    const candidate = {
      jour,
      heure_debut: debut,
      heure_fin: fin,
      enseignant_id: ens.id,
      matiere_id: mat.id,
      salle_id: salle.id,
      type_id: type.id,
      liste_id: grp.id,
    };
    const conflict = trouverConflitSeance(candidate);
    if (conflict) {
      erreurs.push(`Ligne ${lineNum} : ${conflict}`);
      return;
    }
    emploiDuTempsRepository.creerSeance(candidate);
    added += 1;
  });

  tableauDeBordRepository.tracer(compte, 'import', 'emploi du temps', `${added} séance(s) importée(s)`);
  return { message: `${added} séance(s) importée(s).`, added, erreurs };
}
