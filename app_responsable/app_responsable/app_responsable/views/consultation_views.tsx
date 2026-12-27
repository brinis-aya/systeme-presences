import { useEffect, useMemo, useState } from 'react';
import {
  ArrowUpDown,
  DoorOpen,
  Eye,
  FileSpreadsheet,
  FileText,
  Lock,
  Search,
  X,
} from 'lucide-react';
import { apiFetch } from '../../commun/utils/api.ts';
import { exportExcel, exportOfficialPdf } from '../../commun/utils/export.ts';

// ---------- ETUDIANTS (READ-ONLY) ----------
interface EtudiantStat {
  id: number;
  matricule: string;
  nom: string;
  prenom: string;
  niveau: string;
  specialite: string;
  groupes: string[];
  presents: number;
  retards: number;
  absents: number;
  taux: number | null;
  historique: Array<{ date: string; matiere: string; statut: string }>;
}

const STATUT_LABELS: Record<string, { label: string; cls: string }> = {
  present: { label: 'Présent', cls: 'text-emerald-700' },
  en_retard: { label: 'En retard', cls: 'text-amber-700' },
  absent: { label: 'Absent', cls: 'text-rose-700' },
};

export function EtudiantsConsultationView() {
  const [rows, setRows] = useState<EtudiantStat[]>([]);
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState<'nom' | 'matricule' | 'taux'>('nom');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');
  const [page, setPage] = useState(1);
  const pageSize = 8;
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<EtudiantStat | null>(null);

  useEffect(() => {
    setLoading(true);
    apiFetch<EtudiantStat[]>('/api/responsable/etudiants')
      .then(setRows)
      .catch(() => setRows([]))
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = rows.filter(
      (r) =>
        !q ||
        `${r.matricule} ${r.nom} ${r.prenom} ${r.niveau} ${r.specialite} ${r.groupes.join(' ')}`
          .toLowerCase()
          .includes(q),
    );
    list.sort((a, b) => {
      const cmp =
        sortBy === 'taux'
          ? (a.taux ?? -1) - (b.taux ?? -1)
          : a[sortBy].localeCompare(b[sortBy], 'fr');
      return sortDir === 'asc' ? cmp : -cmp;
    });
    return list;
  }, [rows, search, sortBy, sortDir]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const paginated = filtered.slice((page - 1) * pageSize, page * pageSize);

  const toggleSort = (col: 'nom' | 'matricule' | 'taux') => {
    if (sortBy === col) setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    else {
      setSortBy(col);
      setSortDir('asc');
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Étudiants &amp; assiduité</h1>
          <p className="flex items-center gap-1.5 text-sm text-[#64748B]">
            <Lock className="h-3.5 w-3.5" />
            Consultation en lecture seule (gestion des comptes réservée à l&apos;Administrateur).
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() =>
              exportExcel(
                'Étudiants',
                filtered.map((e) => ({
                  Matricule: e.matricule,
                  Nom: e.nom,
                  Prénom: e.prenom,
                  Niveau: e.niveau,
                  Spécialité: e.specialite,
                  Groupes: e.groupes.join(', '),
                  Présents: e.presents,
                  Retards: e.retards,
                  Absents: e.absents,
                  'Taux (%)': e.taux ?? '—',
                })),
                'etudiants_assiduite.xlsx',
              )
            }
            className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
          >
            <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
            Excel
          </button>
          <button
            type="button"
            onClick={() =>
              exportOfficialPdf({
                titre: "Statistiques d'assiduité des étudiants",
                periode: 'Cumul global',
                resume: [{ label: 'Total étudiants', value: String(filtered.length) }],
                columns: ['Matricule', 'Nom & Prénom', 'Niveau', 'Groupes', 'P', 'R', 'A', 'Taux'],
                rows: filtered.map((e) => [
                  e.matricule,
                  `${e.nom} ${e.prenom}`,
                  e.niveau,
                  e.groupes.join(', ') || '—',
                  e.presents,
                  e.retards,
                  e.absents,
                  e.taux !== null ? `${e.taux}%` : '—',
                ]),
                filename: 'etudiants_assiduite.pdf',
              })
            }
            className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
          >
            <FileText className="h-4 w-4 text-rose-600" />
            PDF
          </button>
        </div>
      </div>

      <div className="rounded-xl border border-[#E2E8F0] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2E8F0] p-4">
          <div className="relative w-full max-w-sm">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#94A3B8]" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Rechercher par matricule, nom, groupe..."
              className="w-full rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] py-2 pl-9 pr-3 text-sm outline-none focus:border-[#2563EB] focus:bg-white"
            />
          </div>
          <span className="text-xs font-medium text-[#64748B] tabular-nums">
            {filtered.length} étudiant(s)
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-xs font-semibold text-[#475569]">
              <tr>
                <th className="px-4 py-3">
                  <button type="button" onClick={() => toggleSort('matricule')} className="inline-flex items-center gap-1">
                    Matricule <ArrowUpDown className="h-3.5 w-3.5" />
                  </button>
                </th>
                <th className="px-4 py-3">
                  <button type="button" onClick={() => toggleSort('nom')} className="inline-flex items-center gap-1">
                    Étudiant <ArrowUpDown className="h-3.5 w-3.5" />
                  </button>
                </th>
                <th className="px-4 py-3">Parcours &amp; groupes</th>
                <th className="px-4 py-3 text-center">P / R / A</th>
                <th className="px-4 py-3">
                  <button type="button" onClick={() => toggleSort('taux')} className="inline-flex items-center gap-1">
                    Taux <ArrowUpDown className="h-3.5 w-3.5" />
                  </button>
                </th>
                <th className="px-4 py-3 text-right">Détail</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center text-[#64748B]">
                    Chargement...
                  </td>
                </tr>
              ) : paginated.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center text-[#64748B]">
                    Aucun étudiant trouvé.
                  </td>
                </tr>
              ) : (
                paginated.map((e) => (
                  <tr
                    key={e.id}
                    onClick={() => setSelected(e)}
                    className="cursor-pointer hover:bg-[#F8FAFC]"
                  >
                    <td className="px-4 py-3 font-mono text-xs text-[#334155]">{e.matricule}</td>
                    <td className="px-4 py-3 font-medium text-[#0F172A]">
                      {e.nom} {e.prenom}
                    </td>
                    <td className="px-4 py-3 text-xs text-[#475569]">
                      <div>{e.niveau} · {e.specialite}</div>
                      <div className="text-[#64748B]">{e.groupes.join(', ') || 'Aucun groupe'}</div>
                    </td>
                    <td className="px-4 py-3 text-center font-mono text-xs tabular-nums">
                      <span className="text-emerald-700">{e.presents}</span> /{' '}
                      <span className="text-amber-700">{e.retards}</span> /{' '}
                      <span className="text-rose-700">{e.absents}</span>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`font-mono text-xs font-semibold tabular-nums ${
                          e.taux === null
                            ? 'text-[#64748B]'
                            : e.taux >= 80
                              ? 'text-emerald-700'
                              : e.taux >= 60
                                ? 'text-amber-700'
                                : 'text-rose-700'
                        }`}
                      >
                        {e.taux !== null ? `${e.taux}%` : '—'}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={(ev) => {
                          ev.stopPropagation();
                          setSelected(e);
                        }}
                        className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold text-[#2563EB] hover:bg-[#EFF6FF]"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        Voir
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {totalPages > 1 && (
          <div className="flex items-center justify-between border-t border-[#E2E8F0] px-5 py-3 text-xs text-[#64748B]">
            <span className="tabular-nums">Page {page} / {totalPages}</span>
            <div className="flex gap-1.5">
              <button
                type="button"
                disabled={page === 1}
                onClick={() => setPage((p) => p - 1)}
                className="rounded-lg border border-[#E2E8F0] px-3 py-1 disabled:opacity-40"
              >
                Précédent
              </button>
              <button
                type="button"
                disabled={page === totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="rounded-lg border border-[#E2E8F0] px-3 py-1 disabled:opacity-40"
              >
                Suivant
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Individual detail modal */}
      {selected && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0F172A]/45 p-4">
          <div className="flex max-h-[88vh] w-full max-w-2xl flex-col rounded-xl border border-[#E2E8F0] bg-white shadow-2xl">
            <div className="flex items-start justify-between border-b border-[#E2E8F0] px-6 py-4">
              <div>
                <h2 className="text-lg font-bold text-[#0F172A]">
                  {selected.prenom} {selected.nom}
                </h2>
                <p className="font-mono text-xs text-[#64748B]">
                  {selected.matricule} · {selected.niveau} {selected.specialite}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSelected(null)}
                className="rounded-lg p-1 text-[#64748B] hover:bg-[#F1F5F9]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="space-y-5 overflow-y-auto p-6">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-center">
                  <p className="font-mono text-xl font-bold text-emerald-700 tabular-nums">{selected.presents}</p>
                  <p className="text-xs text-[#64748B]">Présences</p>
                </div>
                <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-center">
                  <p className="font-mono text-xl font-bold text-amber-700 tabular-nums">{selected.retards}</p>
                  <p className="text-xs text-[#64748B]">Retards</p>
                </div>
                <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-center">
                  <p className="font-mono text-xl font-bold text-rose-700 tabular-nums">{selected.absents}</p>
                  <p className="text-xs text-[#64748B]">Absences</p>
                </div>
                <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-center">
                  <p className="font-mono text-xl font-bold text-[#0F172A] tabular-nums">
                    {selected.taux !== null ? `${selected.taux}%` : '—'}
                  </p>
                  <p className="text-xs text-[#64748B]">Taux</p>
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-sm font-semibold text-[#0F172A]">Historique des présences</h3>
                <div className="overflow-x-auto rounded-lg border border-[#E2E8F0]">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-[#F8FAFC] text-xs font-semibold text-[#475569]">
                      <tr>
                        <th className="px-4 py-2.5">Date</th>
                        <th className="px-4 py-2.5">Matière</th>
                        <th className="px-4 py-2.5">Statut</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E2E8F0]">
                      {selected.historique.length === 0 ? (
                        <tr>
                          <td colSpan={3} className="px-4 py-6 text-center text-xs text-[#64748B]">
                            Aucun enregistrement de présence pour cet étudiant.
                          </td>
                        </tr>
                      ) : (
                        selected.historique.map((h, i) => {
                          const st = STATUT_LABELS[h.statut] ?? { label: h.statut, cls: 'text-[#334155]' };
                          return (
                            <tr key={i}>
                              <td className="px-4 py-2.5 font-mono text-xs text-[#475569]">{h.date || '—'}</td>
                              <td className="px-4 py-2.5 text-[#0F172A]">{h.matiere}</td>
                              <td className={`px-4 py-2.5 text-xs font-semibold ${st.cls}`}>{st.label}</td>
                            </tr>
                          );
                        })
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ---------- ENSEIGNANTS (READ-ONLY) ----------
interface EnseignantItem {
  id: number;
  nom: string;
  prenom: string;
  email: string;
  username: string;
  seances: number;
  heuresSemaine: number;
  matieres: string[];
  absencesNotifiees: number;
}

export function EnseignantsConsultationView() {
  const [rows, setRows] = useState<EnseignantItem[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    apiFetch<EnseignantItem[]>('/api/responsable/enseignants')
      .then(setRows)
      .catch(() => setRows([]))
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return rows.filter(
      (e) => !q || `${e.nom} ${e.prenom} ${e.email} ${e.matieres.join(' ')}`.toLowerCase().includes(q),
    );
  }, [rows, search]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Corps enseignant</h1>
          <p className="flex items-center gap-1.5 text-sm text-[#64748B]">
            <Lock className="h-3.5 w-3.5" />
            Consultation en lecture seule de la charge horaire et des absences notifiées.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() =>
              exportExcel(
                'Enseignants',
                filtered.map((e) => ({
                  Nom: `${e.prenom} ${e.nom}`,
                  Email: e.email,
                  Matières: e.matieres.join(', '),
                  Séances: e.seances,
                  'Heures/sem': e.heuresSemaine,
                  'Absences notifiées': e.absencesNotifiees,
                })),
                'enseignants_charge.xlsx',
              )
            }
            className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
          >
            <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
            Excel
          </button>
          <button
            type="button"
            onClick={() =>
              exportOfficialPdf({
                titre: 'Charge horaire du corps enseignant',
                periode: 'Emploi du temps actif',
                resume: [{ label: 'Enseignants', value: String(filtered.length) }],
                columns: ['Enseignant', 'Email', 'Matières', 'Séances', 'H/sem', 'Abs. notifiées'],
                rows: filtered.map((e) => [
                  `${e.prenom} ${e.nom}`,
                  e.email,
                  e.matieres.join(', ') || '—',
                  e.seances,
                  `${e.heuresSemaine} h`,
                  e.absencesNotifiees,
                ]),
                filename: 'enseignants_charge.pdf',
              })
            }
            className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
          >
            <FileText className="h-4 w-4 text-rose-600" />
            PDF
          </button>
        </div>
      </div>

      <div className="rounded-xl border border-[#E2E8F0] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2E8F0] p-4">
          <div className="relative w-full max-w-sm">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#94A3B8]" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Rechercher un enseignant ou une matière..."
              className="w-full rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] py-2 pl-9 pr-3 text-sm outline-none focus:border-[#2563EB] focus:bg-white"
            />
          </div>
          <span className="text-xs font-medium text-[#64748B] tabular-nums">
            {filtered.length} enseignant(s)
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-xs font-semibold text-[#475569]">
              <tr>
                <th className="px-5 py-3">Enseignant</th>
                <th className="px-5 py-3">Email</th>
                <th className="px-5 py-3">Matières enseignées</th>
                <th className="px-5 py-3 text-center">Séances</th>
                <th className="px-5 py-3 text-center">Volume / sem</th>
                <th className="px-5 py-3 text-center">Alertes absence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center text-[#64748B]">
                    Chargement...
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center text-[#64748B]">
                    Aucun enseignant trouvé.
                  </td>
                </tr>
              ) : (
                filtered.map((e) => (
                  <tr key={e.id} className="hover:bg-[#F8FAFC]">
                    <td className="px-5 py-3 font-medium text-[#0F172A]">
                      {e.prenom} {e.nom}
                    </td>
                    <td className="px-5 py-3 text-xs text-[#475569]">{e.email || '—'}</td>
                    <td className="px-5 py-3 text-xs text-[#334155]">{e.matieres.join(', ') || '—'}</td>
                    <td className="px-5 py-3 text-center font-mono text-xs tabular-nums">{e.seances}</td>
                    <td className="px-5 py-3 text-center font-mono text-xs font-semibold text-[#2563EB] tabular-nums">
                      {e.heuresSemaine} h
                    </td>
                    <td className="px-5 py-3 text-center font-mono text-xs tabular-nums">
                      <span className={e.absencesNotifiees > 0 ? 'font-semibold text-rose-700' : 'text-[#64748B]'}>
                        {e.absencesNotifiees}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

// ---------- SALLES (READ-ONLY) ----------
interface SalleItem {
  id: number;
  nom: string;
  type: string;
  capacite: number;
  seances: number;
  heuresSemaine: number;
  tauxOccupation: number;
  statut: 'Occupée' | 'Libre';
  coursActuel: string | null;
}

export function SallesConsultationView() {
  const [rows, setRows] = useState<SalleItem[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    apiFetch<SalleItem[]>('/api/responsable/salles')
      .then(setRows)
      .catch(() => setRows([]))
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return rows.filter((s) => !q || `${s.nom} ${s.type}`.toLowerCase().includes(q));
  }, [rows, search]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Salles &amp; occupation</h1>
          <p className="flex items-center gap-1.5 text-sm text-[#64748B]">
            <Lock className="h-3.5 w-3.5" />
            Consultation en lecture seule (ajout et boîtiers RFID gérés par l&apos;Administrateur).
          </p>
        </div>
        <button
          type="button"
          onClick={() =>
            exportExcel(
              'Salles',
              filtered.map((s) => ({
                Salle: s.nom,
                Type: s.type,
                Capacité: s.capacite,
                Séances: s.seances,
                'Heures/sem': s.heuresSemaine,
                'Occupation (%)': s.tauxOccupation,
                Statut: s.statut,
              })),
              'occupation_salles.xlsx',
            )
          }
          className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
        >
          <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
          Exporter Excel
        </button>
      </div>

      <div className="flex items-center gap-3 rounded-xl border border-[#E2E8F0] bg-white p-3">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#94A3B8]" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Rechercher une salle ou un type..."
            className="w-full rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] py-2 pl-9 pr-3 text-sm outline-none focus:border-[#2563EB] focus:bg-white"
          />
        </div>
        <span className="text-xs font-medium text-[#64748B] tabular-nums">{filtered.length} salle(s)</span>
      </div>

      {loading ? (
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-10 text-center text-sm text-[#64748B]">
          Chargement des salles...
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((s) => {
            const occupied = s.statut === 'Occupée';
            return (
              <div key={s.id} className="rounded-xl border border-[#E2E8F0] bg-white p-5">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#EFF6FF] text-[#2563EB]">
                      <DoorOpen className="h-5 w-5" />
                    </div>
                    <div>
                      <h3 className="text-sm font-bold text-[#0F172A]">{s.nom}</h3>
                      <p className="text-xs text-[#64748B]">
                        {s.type} · {s.capacite > 0 ? `${s.capacite} places` : 'Capacité non renseignée'}
                      </p>
                    </div>
                  </div>
                  <span
                    className={`text-xs font-semibold ${
                      occupied ? 'text-amber-700' : 'text-emerald-700'
                    }`}
                  >
                    {s.statut}
                  </span>
                </div>

                {s.coursActuel && (
                  <p className="mt-3 rounded-lg bg-[#FFFBEB] px-3 py-1.5 text-xs text-amber-800">
                    En cours : <strong>{s.coursActuel}</strong>
                  </p>
                )}

                <div className="mt-4">
                  <div className="mb-1 flex justify-between text-xs text-[#475569] tabular-nums">
                    <span>Occupation hebdomadaire ({s.heuresSemaine} h)</span>
                    <span className="font-mono font-semibold text-[#0F172A]">{s.tauxOccupation}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
                    <div
                      className="h-full rounded-full bg-[#2563EB]"
                      style={{ width: `${s.tauxOccupation}%` }}
                    />
                  </div>
                  <p className="mt-2 text-[11px] text-[#64748B] tabular-nums">
                    {s.seances} séance(s) planifiée(s) sur base de 36 h / semaine.
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
