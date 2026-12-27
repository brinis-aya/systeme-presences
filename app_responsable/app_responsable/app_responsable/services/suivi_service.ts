import { tableauDeBordRepository } from '../../commun/repositories/tableau_de_bord_repository.ts';
import { normaliserTexte } from '../../commun/utils/securite.ts';

export function listerNotificationsFiltrees(filter: string) {
  const all = tableauDeBordRepository.listerNotifications();
  const list = [...all]
    .sort((a, b) => b.horodatage.localeCompare(a.horodatage))
    .filter((n) => {
      if (filter === 'non_traitees') return !n.lue;
      if (filter === 'traitees') return n.lue;
      if (filter === 'enseignant_absent') return n.type === 'enseignant_absent';
      if (filter === 'pv_absence_collective') return n.type === 'pv_absence_collective';
      return true;
    });
  return { notifications: list, nonTraitees: all.filter((n) => !n.lue).length };
}

export function listerPvFiltres(filters: { du: string; au: string; groupe: string; type: string }) {
  const groupeNorm = normaliserTexte(filters.groupe);
  const typeNorm = normaliserTexte(filters.type);
  return [...tableauDeBordRepository.listerPv()]
    .sort((a, b) => b.horodatage.localeCompare(a.horodatage))
    .map((pv) => ({
      ...pv,
      numero: pv.numero ?? `PV-${pv.date_seance.slice(0, 4)}-${String(pv.id).padStart(3, '0')}`,
      type: pv.type ?? 'Absence collective',
      motif: pv.motif ?? "Aucun étudiant présent avant la limite d'entrée.",
      statut: pv.statut ?? 'Émis',
    }))
    .filter((pv) => {
      if (filters.du && pv.date_seance < filters.du) return false;
      if (filters.au && pv.date_seance > filters.au) return false;
      if (groupeNorm && !normaliserTexte(pv.groupe).includes(groupeNorm)) return false;
      if (typeNorm && !normaliserTexte(pv.type).includes(typeNorm)) return false;
      return true;
    });
}
