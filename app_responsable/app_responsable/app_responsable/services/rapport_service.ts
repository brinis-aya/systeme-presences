import { emploiDuTempsRepository } from '../../commun/repositories/emploi_du_temps_repository.ts';
import { referentielRepository } from '../../commun/repositories/referentiel_repository.ts';
import { tableauDeBordRepository } from '../../commun/repositories/tableau_de_bord_repository.ts';
import { utilisateurRepository } from '../../commun/repositories/utilisateur_repository.ts';
import { normaliserTexte, nowFormatted } from '../../commun/utils/securite.ts';
import { calcRate, calcStrictRate } from './tableau_de_bord_service.ts';

export interface RapportFiltres {
  type: string;
  du: string;
  au: string;
  groupeId: number | null;
  matiereId: number | null;
  enseignantId: number | null;
  salleId: number | null;
  etudiantId: number | null;
}

export function genererRapport(f: RapportFiltres) {
  const seances = emploiDuTempsRepository.listerSeances();
  const rapports = tableauDeBordRepository.listerRapports();
  const presences = tableauDeBordRepository.listerPresences();
  const salles = referentielRepository.listerSalles();
  const groupes = emploiDuTempsRepository.listerGroupes();
  const matieres = referentielRepository.listerMatieres();
  const etudiants = utilisateurRepository.listerEtudiantsActifs();
  const enseignants = utilisateurRepository.listerEnseignantsActifs();
  const notifications = tableauDeBordRepository.listerNotifications();
  const pvAbsences = tableauDeBordRepository.listerPv();

  const rapportsFiltered = rapports.filter((r) => {
    const d = r.date_saisie.slice(0, 10);
    if (f.du && d < f.du) return false;
    if (f.au && d > f.au) return false;
    if (f.groupeId && r.liste_id !== f.groupeId) return false;
    if (f.matiereId && r.matiere_id !== f.matiereId) return false;
    if (f.enseignantId) {
      const s = seances.find((sc) => sc.id === r.seance_id);
      if (!s || s.enseignant_id !== f.enseignantId) return false;
    }
    if (f.salleId) {
      const s = seances.find((sc) => sc.id === r.seance_id);
      if (!s || s.salle_id !== f.salleId) return false;
    }
    return true;
  });

  const rIds = new Set(rapportsFiltered.map((r) => r.id));
  const presFiltered = presences.filter(
    (p) => rIds.has(p.rapport_id) && (!f.etudiantId || p.etudiant_id === f.etudiantId),
  );

  const presents = presFiltered.filter((p) => p.statut === 'present').length;
  const retards = presFiltered.filter((p) => p.statut === 'en_retard').length;
  const absents = presFiltered.filter((p) => p.statut === 'absent').length;
  const total = presents + retards + absents;

  const seancesCount = seances.filter((s) => {
    if (f.groupeId && s.liste_id !== f.groupeId) return false;
    if (f.matiereId && s.matiere_id !== f.matiereId) return false;
    if (f.enseignantId && s.enseignant_id !== f.enseignantId) return false;
    if (f.salleId && s.salle_id !== f.salleId) return false;
    return true;
  }).length;

  const occupationAvg =
    salles.length > 0
      ? Math.round(
          (salles.reduce(
            (acc, s) => acc + Math.min(100, (seances.filter((sc) => sc.salle_id === s.id).length * 1.5 * 100) / 36),
            0,
          ) /
            salles.length) *
            10,
        ) / 10
      : 0;

  const synthese = {
    seances: seancesCount,
    presents,
    retards,
    absents,
    tauxPresence: calcRate(presents, retards, absents) ?? 0,
    tauxRetard: calcStrictRate(retards, total) ?? 0,
    tauxAbsence: calcStrictRate(absents, total) ?? 0,
    tauxOccupationSalles: occupationAvg,
  };

  let titre = 'Rapport général du département';
  let columns: string[] = [];
  let rows: Array<Record<string, string | number>> = [];
  let chartData: Array<{ label: string; present: number; en_retard: number; absent: number; taux: number }> = [];

  if (f.type === 'general') {
    titre = 'Rapport général du département';
    columns = ['Matière', 'Groupe', 'Date', 'Présents', 'En retard', 'Absents', 'Taux (%)'];
    rows = rapportsFiltered.map((r) => {
      const ps = presFiltered.filter((p) => p.rapport_id === r.id);
      const pr = ps.filter((p) => p.statut === 'present').length;
      const rt = ps.filter((p) => p.statut === 'en_retard').length;
      const ab = ps.filter((p) => p.statut === 'absent').length;
      return {
        Matière: referentielRepository.trouverMatiere(r.matiere_id)?.nom ?? '—',
        Groupe: emploiDuTempsRepository.trouverGroupe(r.liste_id)?.nom ?? '—',
        Date: r.date_saisie.slice(0, 10),
        Présents: pr,
        'En retard': rt,
        Absents: ab,
        'Taux (%)': calcRate(pr, rt, ab) ?? 0,
      };
    });
    chartData = rows.map((r) => ({ label: String(r.Date), present: Number(r.Présents), en_retard: Number(r['En retard']), absent: Number(r.Absents), taux: Number(r['Taux (%)']) }));
  } else if (f.type === 'groupe') {
    titre = 'Rapport de présence par groupe';
    columns = ['Groupe', 'Niveau / Spécialité', 'Effectif', 'Présents', 'En retard', 'Absents', 'Taux (%)'];
    rows = groupes
      .filter((l) => !f.groupeId || l.id === f.groupeId)
      .map((l) => {
        const gRids = new Set(rapportsFiltered.filter((r) => r.liste_id === l.id).map((r) => r.id));
        const ps = presFiltered.filter((p) => gRids.has(p.rapport_id));
        const pr = ps.filter((p) => p.statut === 'present').length;
        const rt = ps.filter((p) => p.statut === 'en_retard').length;
        const ab = ps.filter((p) => p.statut === 'absent').length;
        const niv = referentielRepository.trouverNiveau(l.niveau_id)?.nom ?? '';
        const spec = referentielRepository.trouverSpecialite(l.specialite_id)?.nom ?? '';
        return {
          Groupe: l.nom,
          'Niveau / Spécialité': `${niv} / ${spec}`,
          Effectif: emploiDuTempsRepository.membresIds(l.id).length,
          Présents: pr,
          'En retard': rt,
          Absents: ab,
          'Taux (%)': calcRate(pr, rt, ab) ?? 0,
        };
      });
    chartData = rows.map((r) => ({ label: String(r.Groupe), present: Number(r.Présents), en_retard: Number(r['En retard']), absent: Number(r.Absents), taux: Number(r['Taux (%)']) }));
  } else if (f.type === 'matiere') {
    titre = 'Rapport de présence par matière';
    columns = ['Matière', 'Code', 'Séances', 'Présents', 'En retard', 'Absents', 'Taux (%)'];
    rows = matieres
      .filter((m) => !f.matiereId || m.id === f.matiereId)
      .map((m) => {
        const mRids = new Set(rapportsFiltered.filter((r) => r.matiere_id === m.id).map((r) => r.id));
        const ps = presFiltered.filter((p) => mRids.has(p.rapport_id));
        const pr = ps.filter((p) => p.statut === 'present').length;
        const rt = ps.filter((p) => p.statut === 'en_retard').length;
        const ab = ps.filter((p) => p.statut === 'absent').length;
        return {
          Matière: m.nom,
          Code: m.code ?? '—',
          Séances: seances.filter((s) => s.matiere_id === m.id).length,
          Présents: pr,
          'En retard': rt,
          Absents: ab,
          'Taux (%)': calcRate(pr, rt, ab) ?? 0,
        };
      });
    chartData = rows.map((r) => ({ label: String(r.Matière), present: Number(r.Présents), en_retard: Number(r['En retard']), absent: Number(r.Absents), taux: Number(r['Taux (%)']) }));
  } else if (f.type === 'etudiant') {
    titre = 'Rapport individuel par étudiant';
    columns = ['Matricule', 'Étudiant', 'Niveau / Spéc.', 'Présents', 'En retard', 'Absents', 'Taux (%)'];
    rows = etudiants
      .filter((e) => !f.etudiantId || e.id === f.etudiantId)
      .map((e) => {
        const ps = presFiltered.filter((p) => p.etudiant_id === e.id);
        const pr = ps.filter((p) => p.statut === 'present').length;
        const rt = ps.filter((p) => p.statut === 'en_retard').length;
        const ab = ps.filter((p) => p.statut === 'absent').length;
        const niv = referentielRepository.trouverNiveau(e.niveau_id)?.nom ?? '';
        const spec = referentielRepository.trouverSpecialite(e.specialite_id)?.nom ?? '';
        return {
          Matricule: e.matricule,
          Étudiant: `${e.prenom} ${e.nom}`,
          'Niveau / Spéc.': `${niv} / ${spec}`,
          Présents: pr,
          'En retard': rt,
          Absents: ab,
          'Taux (%)': calcRate(pr, rt, ab) ?? 0,
        };
      });
    chartData = rows.map((r) => ({ label: String(r.Étudiant).split(' ')[0], present: Number(r.Présents), en_retard: Number(r['En retard']), absent: Number(r.Absents), taux: Number(r['Taux (%)']) }));
  } else if (f.type === 'enseignant') {
    titre = 'Rapport par enseignant';
    columns = ['Enseignant', 'E-mail', 'Séances/sem.', 'Heures/sem.', 'Absences signalées'];
    rows = enseignants
      .filter((e) => !f.enseignantId || e.id === f.enseignantId)
      .map((e) => {
        const cnt = seances.filter((s) => s.enseignant_id === e.id).length;
        const absNotif = notifications.filter(
          (n) => n.type === 'enseignant_absent' && normaliserTexte(n.enseignant) === normaliserTexte(`${e.prenom} ${e.nom}`),
        ).length;
        return {
          Enseignant: `${e.prenom} ${e.nom}`,
          'E-mail': e.email,
          'Séances/sem.': cnt,
          'Heures/sem.': cnt * 1.5,
          'Absences signalées': absNotif,
        };
      });
    chartData = rows.map((r) => ({ label: String(r.Enseignant), present: Number(r['Séances/sem.']), en_retard: Number(r['Absences signalées']), absent: 0, taux: Math.min(100, Number(r['Heures/sem.']) * 5) }));
  } else if (f.type === 'salle') {
    titre = "Rapport d'occupation des salles";
    columns = ['Salle', 'Type', 'Capacité', 'Séances/sem.', 'Heures/sem.', 'Occupation (%)'];
    rows = salles
      .filter((s) => !f.salleId || s.id === f.salleId)
      .map((s) => {
        const cnt = seances.filter((sc) => sc.salle_id === s.id).length;
        const h = cnt * 1.5;
        return {
          Salle: s.nom,
          Type: s.type ?? '—',
          Capacité: s.capacite ?? 0,
          'Séances/sem.': cnt,
          'Heures/sem.': h,
          'Occupation (%)': Math.min(100, Math.round((h / 36) * 100)),
        };
      });
    chartData = rows.map((r) => ({ label: String(r.Salle), present: Number(r['Séances/sem.']), en_retard: 0, absent: 0, taux: Number(r['Occupation (%)']) }));
  } else if (f.type === 'particulieres') {
    titre = 'Rapport des séances particulières';
    columns = ['Date', 'Type', 'Séance', 'Salle', 'Enseignant', 'Statut'];
    rows = notifications
      .filter((n) => (!f.du || n.date_seance >= f.du) && (!f.au || n.date_seance <= f.au))
      .map((n) => ({
        Date: n.date_seance,
        Type: n.type === 'enseignant_absent' ? 'Enseignant absent' : 'Salle sans étudiant',
        Séance: n.seance_libelle ?? '—',
        Salle: n.salle ?? '—',
        Enseignant: n.enseignant ?? '—',
        Statut: n.lue ? 'Traitée' : 'Non traitée',
      }));
    chartData = [
      { label: 'Enseignant absent', present: 0, en_retard: 0, absent: rows.filter((r) => r.Type === 'Enseignant absent').length, taux: 0 },
      { label: 'Salle sans étudiant', present: 0, en_retard: rows.filter((r) => r.Type === 'Salle sans étudiant').length, absent: 0, taux: 0 },
    ];
  } else if (f.type === 'pv') {
    titre = 'Rapport des absences collectives (PV)';
    columns = ['N° PV', 'Date', 'Séance', 'Groupe', 'Salle', 'Enseignant', 'Effectif', 'Statut'];
    rows = pvAbsences
      .filter((pv) => (!f.du || pv.date_seance >= f.du) && (!f.au || pv.date_seance <= f.au))
      .map((pv) => ({
        'N° PV': pv.numero ?? `PV-${pv.id}`,
        Date: pv.date_seance,
        Séance: pv.seance,
        Groupe: pv.groupe,
        Salle: pv.salle,
        Enseignant: pv.enseignant,
        Effectif: pv.effectif,
        Statut: pv.statut ?? 'Émis',
      }));
    chartData = rows.map((r) => ({ label: String(r.Groupe), present: 0, en_retard: 0, absent: Number(r.Effectif), taux: 0 }));
  }

  return {
    type: f.type,
    titre,
    periode: f.du || f.au ? `Du ${f.du || 'début'} au ${f.au || "aujourd'hui"}` : 'Toutes les périodes',
    dateGeneration: nowFormatted(),
    synthese,
    columns,
    rows,
    chartData,
  };
}
