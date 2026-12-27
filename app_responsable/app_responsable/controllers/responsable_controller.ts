import bcrypt from 'bcryptjs';
import express, { type NextFunction, type Request, type Response } from 'express';
import type { ComptePublic } from '../../commun/models/index.ts';
import { emploiDuTempsRepository } from '../../commun/repositories/emploi_du_temps_repository.ts';
import { referentielRepository } from '../../commun/repositories/referentiel_repository.ts';
import { responsableRepository } from '../../commun/repositories/responsable_repository.ts';
import { tableauDeBordRepository } from '../../commun/repositories/tableau_de_bord_repository.ts';
import { utilisateurRepository } from '../../commun/repositories/utilisateur_repository.ts';
import { JOURS_DE_COURS, normaliserTexte, nowFormatted } from '../../commun/utils/securite.ts';
import { getSession, updateSessionCompte } from '../../commun/utils/session.ts';
import {
  importerSeances,
  listerSeancesFiltrees,
  validerPayloadSeance,
} from '../services/emploi_du_temps_service.ts';
import {
  listerEnseignantsCharge,
  listerEtudiantsStats,
  listerGroupesComplets,
  listerSallesOccupation,
} from '../services/pedagogie_service.ts';
import { genererRapport } from '../services/rapport_service.ts';
import { listerNotificationsFiltrees, listerPvFiltres } from '../services/suivi_service.ts';
import { enrichSeance, obtenirTableauDeBord } from '../services/tableau_de_bord_service.ts';

function requireResponsable(req: Request, res: Response, next: NextFunction) {
  const entry = getSession(req);
  if (!entry || entry.compte.role !== 'responsable') {
    res.status(401).json({ error: 'Session Responsable requise.' });
    return;
  }
  (req as Request & { respCompte: ComptePublic }).respCompte = entry.compte;
  next();
}

function getResp(req: Request): ComptePublic {
  return (req as Request & { respCompte: ComptePublic }).respCompte;
}

export function createResponsableController() {
  const router = express.Router();
  router.use(requireResponsable);

  // Meta
  router.get('/meta', (_req, res) => {
    res.json({
      niveaux: referentielRepository.listerNiveaux(),
      specialites: referentielRepository.listerSpecialites(),
      matieres: referentielRepository.listerMatieres(),
      salles: referentielRepository.listerSalles(),
      typesSeance: referentielRepository.listerTypesSeance(),
      jours: JOURS_DE_COURS,
      groupes: emploiDuTempsRepository.listerGroupes().map((l) => ({
        ...l,
        niveau: referentielRepository.trouverNiveau(l.niveau_id)?.nom ?? '',
        specialite: referentielRepository.trouverSpecialite(l.specialite_id)?.nom ?? '',
      })),
      enseignants: utilisateurRepository.listerEnseignantsActifs().map((e) => ({
        id: e.id,
        nom: `${e.prenom} ${e.nom}`,
        email: e.email,
        username: e.username,
      })),
      etudiants: utilisateurRepository.listerEtudiantsActifs().map((e) => ({
        id: e.id,
        matricule: e.matricule,
        nom: e.nom,
        prenom: e.prenom,
        niveau_id: e.niveau_id,
        specialite_id: e.specialite_id,
        niveau: referentielRepository.trouverNiveau(e.niveau_id)?.nom ?? '',
        specialite: referentielRepository.trouverSpecialite(e.specialite_id)?.nom ?? '',
      })),
    });
  });

  // Profil
  router.get('/profile', (req, res) => {
    const user = responsableRepository.trouverParId(getResp(req).id);
    if (!user) {
      res.status(404).json({ error: 'Profil introuvable.' });
      return;
    }
    res.json({
      id: user.id,
      username: user.username,
      nom: user.nom,
      prenom: user.prenom,
      email: user.email,
      telephone: user.telephone ?? '',
      role: 'Responsable du département',
      departement: 'Mathématiques et Informatique',
      faculte: "Faculté des Sciences Exactes et d'Informatique (FSEI)",
      universite: 'Université Abdelhamid Ibn Badis Mostaganem',
    });
  });

  router.put('/profile', (req, res) => {
    const compte = getResp(req);
    const user = responsableRepository.trouverParId(compte.id);
    if (!user) {
      res.status(404).json({ error: 'Profil introuvable.' });
      return;
    }
    const nom = String(req.body?.nom ?? '').trim();
    const prenom = String(req.body?.prenom ?? '').trim();
    const email = String(req.body?.email ?? '').trim();
    const telephone = String(req.body?.telephone ?? '').trim();
    if (!nom || !prenom) {
      res.status(400).json({ error: 'Nom et prénom obligatoires.' });
      return;
    }
    if (email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
      res.status(400).json({ error: 'Adresse e-mail invalide.' });
      return;
    }
    user.nom = nom;
    user.prenom = prenom;
    user.email = email;
    user.telephone = telephone;

    const updatedCompte: ComptePublic = {
      ...compte,
      nom,
      prenom,
      email,
      telephone,
      libelle: `${prenom} ${nom}`.trim() || user.username,
    };
    updateSessionCompte(req, updatedCompte);
    tableauDeBordRepository.tracer(compte, 'modification', 'profil', 'Mise à jour des informations du profil Responsable');
    res.json({ message: 'Profil mis à jour avec succès.', compte: updatedCompte });
  });

  router.put('/profile/password', (req, res) => {
    const compte = getResp(req);
    const user = responsableRepository.trouverParId(compte.id);
    if (!user) {
      res.status(404).json({ error: 'Profil introuvable.' });
      return;
    }
    const current = String(req.body?.currentPassword ?? '');
    const nextPass = String(req.body?.newPassword ?? '');
    if (!bcrypt.compareSync(current, user.mot_de_passe)) {
      res.status(400).json({ error: 'Le mot de passe actuel est incorrect.' });
      return;
    }
    if (nextPass.length < 6) {
      res.status(400).json({ error: 'Le nouveau mot de passe doit contenir au moins 6 caractères.' });
      return;
    }
    user.mot_de_passe = bcrypt.hashSync(nextPass, 8);
    tableauDeBordRepository.tracer(compte, 'sécurité', 'mot de passe', 'Changement du mot de passe Responsable');
    res.json({ message: 'Mot de passe modifié avec succès.' });
  });

  // Tableau de bord
  router.get('/dashboard', (_req, res) => res.json(obtenirTableauDeBord()));

  // Consultations (lecture seule)
  router.get('/etudiants', (req, res) => res.json(listerEtudiantsStats(String(req.query.q ?? ''))));
  router.get('/enseignants', (req, res) => res.json(listerEnseignantsCharge(String(req.query.q ?? ''))));
  router.get('/salles', (req, res) => res.json(listerSallesOccupation(String(req.query.q ?? ''))));

  // Groupes
  router.get('/groupes', (_req, res) => res.json(listerGroupesComplets()));

  router.post('/groupes', (req, res) => {
    const nom = String(req.body?.nom ?? '').trim();
    const niveau_id = Number(req.body?.niveau_id);
    const specialite_id = Number(req.body?.specialite_id);
    if (!nom || !niveau_id || !specialite_id) {
      res.status(400).json({ error: 'Nom, niveau et spécialité obligatoires.' });
      return;
    }
    if (emploiDuTempsRepository.listerGroupes().some((l) => normaliserTexte(l.nom) === normaliserTexte(nom))) {
      res.status(409).json({ error: `Le groupe « ${nom} » existe déjà.` });
      return;
    }
    const created = emploiDuTempsRepository.creerGroupe({ nom, niveau_id, specialite_id });
    tableauDeBordRepository.tracer(getResp(req), 'création', 'groupe', nom);
    res.status(201).json({ message: `Groupe « ${nom} » créé.`, id: created.id });
  });

  router.put('/groupes/:id', (req, res) => {
    const id = Number(req.params.id);
    const groupe = emploiDuTempsRepository.trouverGroupe(id);
    if (!groupe) {
      res.status(404).json({ error: 'Groupe introuvable.' });
      return;
    }
    const nom = String(req.body?.nom ?? '').trim();
    const niveau_id = Number(req.body?.niveau_id);
    const specialite_id = Number(req.body?.specialite_id);
    if (!nom || !niveau_id || !specialite_id) {
      res.status(400).json({ error: 'Nom, niveau et spécialité obligatoires.' });
      return;
    }
    if (emploiDuTempsRepository.listerGroupes().some((l) => l.id !== id && normaliserTexte(l.nom) === normaliserTexte(nom))) {
      res.status(409).json({ error: `Le groupe « ${nom} » existe déjà.` });
      return;
    }
    groupe.nom = nom;
    groupe.niveau_id = niveau_id;
    groupe.specialite_id = specialite_id;
    tableauDeBordRepository.tracer(getResp(req), 'modification', 'groupe', nom);
    res.json({ message: `Groupe « ${nom} » mis à jour.` });
  });

  router.delete('/groupes/:id', (req, res) => {
    const id = Number(req.params.id);
    const groupe = emploiDuTempsRepository.trouverGroupe(id);
    if (!groupe) {
      res.status(404).json({ error: 'Groupe introuvable.' });
      return;
    }
    const usedSeances = emploiDuTempsRepository.listerSeances().filter((s) => s.liste_id === id).length;
    if (usedSeances > 0) {
      res.status(409).json({ error: `Suppression impossible : ce groupe est utilisé dans ${usedSeances} séance(s) d'emploi du temps.` });
      return;
    }
    emploiDuTempsRepository.supprimerGroupe(id);
    tableauDeBordRepository.tracer(getResp(req), 'suppression', 'groupe', groupe.nom);
    res.json({ message: `Groupe « ${groupe.nom} » supprimé.` });
  });

  router.post('/groupes/:id/etudiants', (req, res) => {
    const liste_id = Number(req.params.id);
    const etudiant_id = Number(req.body?.etudiant_id);
    const groupe = emploiDuTempsRepository.trouverGroupe(liste_id);
    const etu = utilisateurRepository.trouverEtudiantActif(etudiant_id);
    if (!groupe || !etu) {
      res.status(404).json({ error: 'Groupe ou étudiant introuvable.' });
      return;
    }
    if (emploiDuTempsRepository.membresIds(liste_id).includes(etudiant_id)) {
      res.status(409).json({ error: `${etu.prenom} ${etu.nom} est déjà inscrit dans ce groupe.` });
      return;
    }
    emploiDuTempsRepository.ajouterMembre(liste_id, etudiant_id);
    tableauDeBordRepository.tracer(getResp(req), 'ajout membre', 'groupe', `${etu.matricule} -> ${groupe.nom}`);
    res.json({ message: `${etu.prenom} ${etu.nom} ajouté(e) au groupe ${groupe.nom}.` });
  });

  router.delete('/groupes/:id/etudiants/:etudiantId', (req, res) => {
    const liste_id = Number(req.params.id);
    const etudiant_id = Number(req.params.etudiantId);
    const groupe = emploiDuTempsRepository.trouverGroupe(liste_id);
    if (!groupe) {
      res.status(404).json({ error: 'Groupe introuvable.' });
      return;
    }
    emploiDuTempsRepository.retirerMembre(liste_id, etudiant_id);
    tableauDeBordRepository.tracer(getResp(req), 'retrait membre', 'groupe', `Étudiant #${etudiant_id} retiré de ${groupe.nom}`);
    res.json({ message: `Étudiant retiré du groupe ${groupe.nom}.` });
  });

  router.post('/groupes/:id/import', (req, res) => {
    const liste_id = Number(req.params.id);
    const groupe = emploiDuTempsRepository.trouverGroupe(liste_id);
    if (!groupe) {
      res.status(404).json({ error: 'Groupe introuvable.' });
      return;
    }
    const lignes = Array.isArray(req.body?.lignes) ? req.body.lignes : [];
    let added = 0;
    const erreurs: string[] = [];
    lignes.forEach((raw: Record<string, string>, idx: number) => {
      const matricule = String(raw.matricule ?? '').trim();
      if (!matricule) {
        erreurs.push(`Ligne ${idx + 2} : matricule vide.`);
        return;
      }
      const etu = utilisateurRepository.listerEtudiantsActifs().find((e) => e.matricule === matricule);
      if (!etu) {
        erreurs.push(`Ligne ${idx + 2} : matricule « ${matricule} » introuvable.`);
        return;
      }
      if (!emploiDuTempsRepository.membresIds(liste_id).includes(etu.id)) {
        emploiDuTempsRepository.ajouterMembre(liste_id, etu.id);
        added += 1;
      }
    });
    tableauDeBordRepository.tracer(getResp(req), 'import', 'groupe', `${added} étudiant(s) importé(s) dans ${groupe.nom}`);
    res.json({ message: `${added} étudiant(s) ajouté(s) au groupe ${groupe.nom}.`, added, erreurs });
  });

  // Matières
  router.get('/matieres', (req, res) => {
    const q = normaliserTexte(String(req.query.q ?? ''));
    const seances = emploiDuTempsRepository.listerSeances();
    res.json(
      referentielRepository
        .listerMatieres()
        .filter((m) => !q || normaliserTexte(`${m.nom} ${m.code ?? ''}`).includes(q))
        .map((m) => ({
          ...m,
          code: m.code ?? '',
          seances: seances.filter((s) => s.matiere_id === m.id).length,
        })),
    );
  });

  router.post('/matieres', (req, res) => {
    const nom = String(req.body?.nom ?? '').trim();
    const code = String(req.body?.code ?? '').trim().toUpperCase();
    if (!nom) {
      res.status(400).json({ error: 'Le nom de la matière est obligatoire.' });
      return;
    }
    if (referentielRepository.listerMatieres().some((m) => normaliserTexte(m.nom) === normaliserTexte(nom))) {
      res.status(409).json({ error: `La matière « ${nom} » existe déjà.` });
      return;
    }
    const created = referentielRepository.creerMatiere(nom, code);
    tableauDeBordRepository.tracer(getResp(req), 'création', 'matière', nom);
    res.status(201).json({ message: `Matière « ${nom} » ajoutée.`, id: created.id });
  });

  router.put('/matieres/:id', (req, res) => {
    const id = Number(req.params.id);
    const mat = referentielRepository.trouverMatiere(id);
    if (!mat) {
      res.status(404).json({ error: 'Matière introuvable.' });
      return;
    }
    const nom = String(req.body?.nom ?? '').trim();
    const code = String(req.body?.code ?? '').trim().toUpperCase();
    if (!nom) {
      res.status(400).json({ error: 'Le nom de la matière est obligatoire.' });
      return;
    }
    if (referentielRepository.listerMatieres().some((m) => m.id !== id && normaliserTexte(m.nom) === normaliserTexte(nom))) {
      res.status(409).json({ error: `La matière « ${nom} » existe déjà.` });
      return;
    }
    mat.nom = nom;
    mat.code = code;
    tableauDeBordRepository.tracer(getResp(req), 'modification', 'matière', nom);
    res.json({ message: `Matière « ${nom} » mise à jour.` });
  });

  router.delete('/matieres/:id', (req, res) => {
    const id = Number(req.params.id);
    const mat = referentielRepository.trouverMatiere(id);
    if (!mat) {
      res.status(404).json({ error: 'Matière introuvable.' });
      return;
    }
    const used = emploiDuTempsRepository.listerSeances().filter((s) => s.matiere_id === id).length;
    if (used > 0) {
      res.status(409).json({ error: `Suppression impossible : « ${mat.nom} » est utilisée dans ${used} séance(s).` });
      return;
    }
    referentielRepository.supprimerMatiere(id);
    tableauDeBordRepository.tracer(getResp(req), 'suppression', 'matière', mat.nom);
    res.json({ message: `Matière « ${mat.nom} » supprimée.` });
  });

  router.post('/matieres/import', (req, res) => {
    const lignes = Array.isArray(req.body?.lignes) ? req.body.lignes : [];
    let added = 0;
    const ignorees: string[] = [];
    for (const raw of lignes) {
      const nom = String(raw.nom ?? raw.matiere ?? '').trim();
      const code = String(raw.code ?? '').trim().toUpperCase();
      if (!nom) continue;
      if (referentielRepository.listerMatieres().some((m) => normaliserTexte(m.nom) === normaliserTexte(nom))) {
        ignorees.push(nom);
        continue;
      }
      referentielRepository.creerMatiere(nom, code);
      added += 1;
    }
    tableauDeBordRepository.tracer(getResp(req), 'import', 'matière', `${added} matière(s) importée(s)`);
    res.json({ message: `${added} matière(s) importée(s).`, added, ignorees });
  });

  // Emploi du temps
  router.get('/seances', (req, res) => {
    res.json(
      listerSeancesFiltrees({
        matId: req.query.matiere_id ? Number(req.query.matiere_id) : null,
        grpId: req.query.groupe_id ? Number(req.query.groupe_id) : null,
        nivId: req.query.niveau_id ? Number(req.query.niveau_id) : null,
        ensId: req.query.enseignant_id ? Number(req.query.enseignant_id) : null,
        salleId: req.query.salle_id ? Number(req.query.salle_id) : null,
      }),
    );
  });

  router.post('/seances', (req, res) => {
    const result = validerPayloadSeance(req.body ?? {});
    if (result.error || !result.candidate) {
      res.status(400).json({ error: result.error });
      return;
    }
    const created = emploiDuTempsRepository.creerSeance(result.candidate);
    const enriched = enrichSeance(created);
    tableauDeBordRepository.tracer(getResp(req), 'création', 'séance', `${enriched.matiere} (${enriched.jour} ${enriched.heure_debut}-${enriched.heure_fin})`);
    res.status(201).json({ message: 'Séance ajoutée à l’emploi du temps.', seance: enriched });
  });

  router.put('/seances/:id', (req, res) => {
    const id = Number(req.params.id);
    if (!emploiDuTempsRepository.trouverSeance(id)) {
      res.status(404).json({ error: 'Séance introuvable.' });
      return;
    }
    const result = validerPayloadSeance(req.body ?? {}, id);
    if (result.error || !result.candidate) {
      res.status(400).json({ error: result.error });
      return;
    }
    const updated = emploiDuTempsRepository.mettreAJourSeance(id, result.candidate)!;
    const enriched = enrichSeance(updated);
    tableauDeBordRepository.tracer(getResp(req), 'modification', 'séance', `${enriched.matiere} (${enriched.jour} ${enriched.heure_debut}-${enriched.heure_fin})`);
    res.json({ message: 'Séance modifiée avec succès.', seance: enriched });
  });

  router.post('/seances/:id/duplicate', (req, res) => {
    const id = Number(req.params.id);
    const orig = emploiDuTempsRepository.trouverSeance(id);
    if (!orig) {
      res.status(404).json({ error: 'Séance introuvable.' });
      return;
    }
    const result = validerPayloadSeance({
      jour: req.body?.jour ?? orig.jour,
      heure_debut: req.body?.heure_debut ?? orig.heure_debut,
      heure_fin: req.body?.heure_fin ?? orig.heure_fin,
      enseignant_id: req.body?.enseignant_id ?? orig.enseignant_id,
      matiere_id: req.body?.matiere_id ?? orig.matiere_id,
      salle_id: req.body?.salle_id ?? orig.salle_id,
      type_id: req.body?.type_id ?? orig.type_id,
      liste_id: req.body?.liste_id ?? orig.liste_id,
    });
    if (result.error || !result.candidate) {
      res.status(400).json({ error: result.error });
      return;
    }
    const created = emploiDuTempsRepository.creerSeance(result.candidate);
    const enriched = enrichSeance(created);
    tableauDeBordRepository.tracer(getResp(req), 'duplication', 'séance', `${enriched.matiere} (${enriched.jour} ${enriched.heure_debut}-${enriched.heure_fin})`);
    res.status(201).json({ message: 'Séance dupliquée.', seance: enriched });
  });

  router.delete('/seances/:id', (req, res) => {
    const id = Number(req.params.id);
    const orig = emploiDuTempsRepository.trouverSeance(id);
    if (!orig) {
      res.status(404).json({ error: 'Séance introuvable.' });
      return;
    }
    emploiDuTempsRepository.supprimerSeance(id);
    tableauDeBordRepository.tracer(getResp(req), 'suppression', 'séance', `Séance #${id} (${orig.jour} ${orig.heure_debut}-${orig.heure_fin})`);
    res.json({ message: 'Séance supprimée.' });
  });

  router.post('/seances/import', (req, res) => {
    const lignes = Array.isArray(req.body?.lignes) ? req.body.lignes : [];
    res.json(importerSeances(getResp(req), lignes));
  });

  // Notifications
  router.get('/notifications', (req, res) => {
    res.json(listerNotificationsFiltrees(String(req.query.filter ?? 'all')));
  });

  router.patch('/notifications/:id/traiter', (req, res) => {
    const id = Number(req.params.id);
    const notif = tableauDeBordRepository.trouverNotification(id);
    if (!notif) {
      res.status(404).json({ error: 'Notification introuvable.' });
      return;
    }
    const compte = getResp(req);
    notif.lue = true;
    notif.traitee_le = nowFormatted();
    notif.traitee_par = compte.libelle;
    tableauDeBordRepository.tracer(compte, 'traitement', 'notification', `Notification #${id} marquée comme traitée`);
    res.json({ message: 'Notification marquée comme traitée.' });
  });

  router.post('/notifications/traiter-tout', (req, res) => {
    const compte = getResp(req);
    const now = nowFormatted();
    let count = 0;
    for (const n of tableauDeBordRepository.listerNotifications()) {
      if (!n.lue) {
        n.lue = true;
        n.traitee_le = now;
        n.traitee_par = compte.libelle;
        count += 1;
      }
    }
    tableauDeBordRepository.tracer(compte, 'traitement groupé', 'notifications', `${count} notification(s) traitée(s)`);
    res.json({ message: `${count} notification(s) marquée(s) comme traitée(s).` });
  });

  // PV d'absence collective
  router.get('/pv', (req, res) => {
    res.json(
      listerPvFiltres({
        du: String(req.query.du ?? '').trim(),
        au: String(req.query.au ?? '').trim(),
        groupe: String(req.query.groupe ?? ''),
        type: String(req.query.type ?? ''),
      }),
    );
  });

  // Historique corrections
  router.get('/historique-corrections', (req, res) => {
    const q = normaliserTexte(String(req.query.q ?? ''));
    res.json(
      [...tableauDeBordRepository.listerCorrections()]
        .sort((a, b) => b.horodatage.localeCompare(a.horodatage))
        .filter((c) => !q || normaliserTexte(`${c.auteur} ${c.etudiant} ${c.seance} ${c.motif}`).includes(q)),
    );
  });

  // Paramètres des seuils
  router.get('/parametres', (_req, res) => {
    res.json(tableauDeBordRepository.getParametresSeuils());
  });

  router.put('/parametres', (req, res) => {
    const seuil_retard = Number(req.body?.seuil_retard);
    const delai_enseignant_absent = Number(req.body?.delai_enseignant_absent);
    const delai_salle_vide = Number(req.body?.delai_salle_vide);
    const delai_sortie_non_badgee = Number(req.body?.delai_sortie_non_badgee);
    const delai_entree_enseignant = Number(req.body?.delai_entree_enseignant);

    const nums = [seuil_retard, delai_enseignant_absent, delai_salle_vide, delai_sortie_non_badgee, delai_entree_enseignant];
    if (nums.some((n) => !Number.isFinite(n) || n < 1 || n > 120)) {
      res.status(400).json({ error: 'Toutes les durées doivent être comprises entre 1 et 120 minutes.' });
      return;
    }
    if (delai_salle_vide < seuil_retard) {
      res.status(400).json({
        error: `Règle métier violée : le délai de salle sans étudiant (${delai_salle_vide} min) ne peut pas être inférieur au seuil de retard (${seuil_retard} min).`,
      });
      return;
    }
    const compte = getResp(req);
    const updated = tableauDeBordRepository.setParametresSeuils({
      seuil_retard,
      delai_enseignant_absent,
      delai_salle_vide,
      delai_sortie_non_badgee,
      delai_entree_enseignant,
      updated_at: nowFormatted(),
      updated_by: compte.libelle,
    });
    tableauDeBordRepository.tracer(
      compte,
      'modification',
      'paramètres seuils',
      `retard=${seuil_retard}m, ens_absent=${delai_enseignant_absent}m, salle_vide=${delai_salle_vide}m`,
    );
    res.json({ message: 'Paramètres des seuils enregistrés et appliqués au serveur local.', parametres: updated });
  });

  // 8 rapports & statistiques
  router.get('/rapports', (req, res) => {
    res.json(
      genererRapport({
        type: String(req.query.type ?? 'general'),
        du: String(req.query.du ?? '').trim(),
        au: String(req.query.au ?? '').trim(),
        groupeId: req.query.groupe_id ? Number(req.query.groupe_id) : null,
        matiereId: req.query.matiere_id ? Number(req.query.matiere_id) : null,
        enseignantId: req.query.enseignant_id ? Number(req.query.enseignant_id) : null,
        salleId: req.query.salle_id ? Number(req.query.salle_id) : null,
        etudiantId: req.query.etudiant_id ? Number(req.query.etudiant_id) : null,
      }),
    );
  });

  return router;
}
