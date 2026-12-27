import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  Bell,
  Check,
  CheckCheck,
  Eye,
  FileSpreadsheet,
  FileText,
  Printer,
  Search,
  X,
} from 'lucide-react';
import { apiFetch } from '../../commun/utils/api.ts';
import { exportExcel, exportOfficialPdf, exportPvPdf } from '../../commun/utils/export.ts';

// ---------- NOTIFICATIONS ----------
interface NotifItem {
  id: number;
  type: 'enseignant_absent' | 'pv_absence_collective';
  titre: string;
  message: string;
  horodatage: string;
  lue: boolean;
  traitee_le?: string;
  traitee_par?: string;
  salle?: string;
  enseignant?: string;
  seance_libelle?: string;
}

const NOTIF_FILTERS = [
  { key: 'all', label: 'Toutes' },
  { key: 'non_traitees', label: 'Non traitées' },
  { key: 'traitees', label: 'Traitées' },
  { key: 'enseignant_absent', label: 'Enseignant absent' },
  { key: 'pv_absence_collective', label: 'Salle vide / PV' },
];

export function NotificationsView({ onChanged }: { onChanged?: (unreadCount: number) => void }) {
  const [filter, setFilter] = useState('all');
  const [items, setItems] = useState<NotifItem[]>([]);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiFetch<{ notifications: NotifItem[]; nonTraitees: number }>(
        `/api/responsable/notifications?filter=${encodeURIComponent(filter)}`,
      );
      setItems(res.notifications);
      setUnread(res.nonTraitees);
      onChanged?.(res.nonTraitees);
    } finally {
      setLoading(false);
    }
  }, [filter, onChanged]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const notify = (text: string) => {
    setToast(text);
    window.setTimeout(() => setToast(null), 3500);
  };

  const handleMarkOne = async (id: number) => {
    const res = await apiFetch<{ message: string }>(`/api/responsable/notifications/${id}/traiter`, {
      method: 'PATCH',
    });
    notify(res.message);
    await loadData();
  };

  const handleMarkAll = async () => {
    const res = await apiFetch<{ message: string }>('/api/responsable/notifications/traiter-tout', {
      method: 'POST',
    });
    notify(res.message);
    await loadData();
  };

  return (
    <div className="space-y-5">
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800 shadow-lg">
          {toast}
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Notifications &amp; alertes</h1>
          <p className="text-sm text-[#64748B]">
            Suivez les retards enseignants et les salles vides détectés automatiquement par les boîtiers RFID.
          </p>
        </div>
        {unread > 0 && (
          <button
            type="button"
            onClick={handleMarkAll}
            className="flex items-center gap-1.5 rounded-lg bg-[#2563EB] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#1D4ED8]"
          >
            <CheckCheck className="h-4 w-4" />
            Tout marquer comme traité ({unread})
          </button>
        )}
      </div>

      {/* Filter tabs */}
      <div className="flex flex-wrap gap-1.5 rounded-xl border border-[#E2E8F0] bg-white p-1.5">
        {NOTIF_FILTERS.map((f) => (
          <button
            key={f.key}
            type="button"
            onClick={() => setFilter(f.key)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              filter === f.key
                ? 'bg-[#0F1B35] text-white'
                : 'text-[#475569] hover:bg-[#F1F5F9] hover:text-[#0F172A]'
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      <div className="space-y-3">
        {loading ? (
          <div className="rounded-xl border border-[#E2E8F0] bg-white p-10 text-center text-sm text-[#64748B]">
            Chargement des notifications...
          </div>
        ) : items.length === 0 ? (
          <div className="rounded-xl border border-[#E2E8F0] bg-white p-10 text-center">
            <Bell className="mx-auto mb-2 h-8 w-8 text-[#CBD5E1]" />
            <p className="text-sm font-medium text-[#475569]">Aucune notification dans cette catégorie.</p>
          </div>
        ) : (
          items.map((n) => (
            <div
              key={n.id}
              className={`rounded-xl border p-5 transition ${
                n.lue ? 'border-[#E2E8F0] bg-white' : 'border-amber-200 bg-[#FFFDF7]'
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex min-w-0 items-start gap-3">
                  <div
                    className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${
                      n.type === 'enseignant_absent'
                        ? 'bg-amber-100 text-amber-700'
                        : 'bg-rose-100 text-rose-700'
                    }`}
                  >
                    <AlertTriangle className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-sm font-bold text-[#0F172A]">{n.titre}</h3>
                      <span
                        className={`text-[11px] font-semibold ${
                          n.lue ? 'text-emerald-700' : 'text-amber-700'
                        }`}
                      >
                        {n.lue ? 'Traitée' : 'Non traitée'}
                      </span>
                    </div>
                    <p className="mt-1 text-sm text-[#334155]">{n.message}</p>
                    <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-[#64748B]">
                      <span className="font-mono">{n.horodatage}</span>
                      {n.salle && <span>Salle : {n.salle}</span>}
                      {n.enseignant && <span>Enseignant : {n.enseignant}</span>}
                      {n.traitee_par && (
                        <span>
                          Traitée par {n.traitee_par} ({n.traitee_le})
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {!n.lue && (
                  <button
                    type="button"
                    onClick={() => handleMarkOne(n.id)}
                    className="flex shrink-0 items-center gap-1.5 rounded-lg border border-[#CBD5E1] bg-white px-3 py-1.5 text-xs font-semibold text-[#0F172A] hover:border-[#2563EB] hover:text-[#2563EB]"
                  >
                    <Check className="h-3.5 w-3.5" />
                    Marquer traitée
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

// ---------- PROCES-VERBAUX ----------
interface PvItem {
  id: number;
  numero: string;
  type: string;
  date_seance: string;
  horodatage: string;
  seance: string;
  salle: string;
  enseignant: string;
  groupe: string;
  enseignant_arrive_le: string;
  effectif: number;
  motif: string;
  statut: string;
}

export function ProcesVerbauxView() {
  const [items, setItems] = useState<PvItem[]>([]);
  const [du, setDu] = useState('');
  const [au, setAu] = useState('');
  const [groupe, setGroupe] = useState('');
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<PvItem | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const qs = new URLSearchParams();
      if (du) qs.set('du', du);
      if (au) qs.set('au', au);
      if (groupe) qs.set('groupe', groupe);
      const data = await apiFetch<PvItem[]>(`/api/responsable/pv?${qs.toString()}`);
      setItems(data);
    } finally {
      setLoading(false);
    }
  }, [du, au, groupe]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Procès-verbaux d&apos;absence collective</h1>
          <p className="text-sm text-[#64748B]">
            Documents officiels générés uniquement lorsque l&apos;enseignant est présent et la salle vide après le délai paramétré.
          </p>
        </div>
        <button
          type="button"
          onClick={() => window.print()}
          className="no-print flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
        >
          <Printer className="h-4 w-4" />
          Imprimer
        </button>
      </div>

      <div className="no-print grid gap-3 rounded-xl border border-[#E2E8F0] bg-white p-4 sm:grid-cols-3">
        <div>
          <label className="mb-1 block text-xs font-semibold text-[#475569]">Date début</label>
          <input
            type="date"
            value={du}
            onChange={(e) => setDu(e.target.value)}
            className="w-full rounded-lg border border-[#E2E8F0] px-3 py-1.5 text-sm outline-none focus:border-[#2563EB]"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-semibold text-[#475569]">Date fin</label>
          <input
            type="date"
            value={au}
            onChange={(e) => setAu(e.target.value)}
            className="w-full rounded-lg border border-[#E2E8F0] px-3 py-1.5 text-sm outline-none focus:border-[#2563EB]"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-semibold text-[#475569]">Groupe</label>
          <input
            type="text"
            value={groupe}
            onChange={(e) => setGroupe(e.target.value)}
            placeholder="Filtrer par groupe..."
            className="w-full rounded-lg border border-[#E2E8F0] px-3 py-1.5 text-sm outline-none focus:border-[#2563EB]"
          />
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-[#E2E8F0] bg-white">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-xs font-semibold text-[#475569]">
            <tr>
              <th className="px-4 py-3">Référence</th>
              <th className="px-4 py-3">Date</th>
              <th className="px-4 py-3">Séance</th>
              <th className="px-4 py-3">Groupe</th>
              <th className="px-4 py-3">Enseignant</th>
              <th className="px-4 py-3 text-center">Effectif</th>
              <th className="no-print px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E2E8F0]">
            {loading ? (
              <tr>
                <td colSpan={7} className="px-4 py-10 text-center text-[#64748B]">
                  Chargement...
                </td>
              </tr>
            ) : items.length === 0 ? (
              <tr>
                <td colSpan={7} className="px-4 py-10 text-center text-[#64748B]">
                  Aucun procès-verbal trouvé.
                </td>
              </tr>
            ) : (
              items.map((pv) => (
                <tr key={pv.id} className="hover:bg-[#F8FAFC]">
                  <td className="px-4 py-3 font-mono text-xs font-semibold text-[#2563EB]">{pv.numero}</td>
                  <td className="px-4 py-3 font-mono text-xs text-[#475569]">{pv.date_seance}</td>
                  <td className="px-4 py-3 font-medium text-[#0F172A]">{pv.seance}</td>
                  <td className="px-4 py-3 text-xs text-[#334155]">{pv.groupe}</td>
                  <td className="px-4 py-3 text-xs text-[#334155]">{pv.enseignant}</td>
                  <td className="px-4 py-3 text-center font-mono text-xs tabular-nums">{pv.effectif}</td>
                  <td className="no-print px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => setSelected(pv)}
                        className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold text-[#2563EB] hover:bg-[#EFF6FF]"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        Détails
                      </button>
                      <button
                        type="button"
                        onClick={() => exportPvPdf(pv)}
                        className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold text-rose-700 hover:bg-[#FEF2F2]"
                      >
                        <FileText className="h-3.5 w-3.5" />
                        PDF
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {selected && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0F172A]/45 p-4">
          <div className="w-full max-w-lg rounded-xl border border-[#E2E8F0] bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between border-b border-[#E2E8F0] pb-3">
              <div>
                <p className="font-mono text-xs font-semibold text-[#2563EB]">{selected.numero}</p>
                <h2 className="text-lg font-bold text-[#0F172A]">Procès-verbal d&apos;absence collective</h2>
              </div>
              <button
                type="button"
                onClick={() => setSelected(null)}
                className="rounded-lg p-1 text-[#64748B] hover:bg-[#F1F5F9]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div>
                <dt className="text-xs text-[#64748B]">Date de séance</dt>
                <dd className="font-mono font-medium text-[#0F172A]">{selected.date_seance}</dd>
              </div>
              <div>
                <dt className="text-xs text-[#64748B]">Statut</dt>
                <dd className="font-semibold text-[#0F172A]">{selected.statut}</dd>
              </div>
              <div className="col-span-2">
                <dt className="text-xs text-[#64748B]">Séance</dt>
                <dd className="font-medium text-[#0F172A]">{selected.seance}</dd>
              </div>
              <div>
                <dt className="text-xs text-[#64748B]">Salle</dt>
                <dd className="text-[#0F172A]">{selected.salle}</dd>
              </div>
              <div>
                <dt className="text-xs text-[#64748B]">Groupe</dt>
                <dd className="text-[#0F172A]">{selected.groupe}</dd>
              </div>
              <div>
                <dt className="text-xs text-[#64748B]">Enseignant présent</dt>
                <dd className="text-[#0F172A]">{selected.enseignant}</dd>
              </div>
              <div>
                <dt className="text-xs text-[#64748B]">Arrivée enseignant</dt>
                <dd className="font-mono text-[#0F172A]">{selected.enseignant_arrive_le}</dd>
              </div>
              <div className="col-span-2">
                <dt className="text-xs text-[#64748B]">Motif</dt>
                <dd className="text-[#334155]">{selected.motif}</dd>
              </div>
            </dl>
            <div className="mt-6 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => window.print()}
                className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] px-3.5 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
              >
                <Printer className="h-4 w-4" />
                Imprimer
              </button>
              <button
                type="button"
                onClick={() => exportPvPdf(selected)}
                className="flex items-center gap-1.5 rounded-lg bg-[#2563EB] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#1D4ED8]"
              >
                <FileText className="h-4 w-4" />
                Télécharger PDF
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ---------- HISTORIQUE DES CORRECTIONS ----------
interface CorrectionItem {
  id: number;
  horodatage: string;
  auteur: string;
  etudiant: string;
  seance: string;
  ancien_statut: string;
  nouveau_statut: string;
  motif: string;
}

export function HistoriqueCorrectionsView() {
  const [rows, setRows] = useState<CorrectionItem[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    apiFetch<CorrectionItem[]>(`/api/responsable/historique-corrections?q=${encodeURIComponent(search)}`)
      .then(setRows)
      .catch(() => setRows([]))
      .finally(() => setLoading(false));
  }, [search]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Historique des corrections de présence</h1>
          <p className="text-sm text-[#64748B]">
            Journal en lecture seule des ajustements effectués sur les feuilles de présence.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() =>
              exportExcel(
                'Corrections',
                rows.map((c) => ({
                  Horodatage: c.horodatage,
                  Auteur: c.auteur,
                  Étudiant: c.etudiant,
                  Séance: c.seance,
                  'Ancien statut': c.ancien_statut,
                  'Nouveau statut': c.nouveau_statut,
                  Motif: c.motif,
                })),
                'historique_corrections.xlsx',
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
                titre: 'Historique des corrections de présence',
                periode: 'Journal complet',
                columns: ['Date', 'Auteur', 'Étudiant', 'Séance', 'Ancien', 'Nouveau', 'Motif'],
                rows: rows.map((c) => [
                  c.horodatage,
                  c.auteur,
                  c.etudiant,
                  c.seance,
                  c.ancien_statut,
                  c.nouveau_statut,
                  c.motif,
                ]),
                filename: 'historique_corrections.pdf',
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
        <div className="border-b border-[#E2E8F0] p-4">
          <div className="relative w-full max-w-sm">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#94A3B8]" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Rechercher par auteur, étudiant, motif..."
              className="w-full rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] py-2 pl-9 pr-3 text-sm outline-none focus:border-[#2563EB] focus:bg-white"
            />
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-xs font-semibold text-[#475569]">
              <tr>
                <th className="px-4 py-3">Date &amp; heure</th>
                <th className="px-4 py-3">Auteur</th>
                <th className="px-4 py-3">Étudiant</th>
                <th className="px-4 py-3">Séance</th>
                <th className="px-4 py-3">Transition</th>
                <th className="px-4 py-3">Motif</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center text-[#64748B]">
                    Chargement...
                  </td>
                </tr>
              ) : rows.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center text-[#64748B]">
                    Aucune correction enregistrée.
                  </td>
                </tr>
              ) : (
                rows.map((c) => (
                  <tr key={c.id} className="hover:bg-[#F8FAFC]">
                    <td className="px-4 py-3 font-mono text-xs text-[#475569]">{c.horodatage}</td>
                    <td className="px-4 py-3 font-medium text-[#0F172A]">{c.auteur}</td>
                    <td className="px-4 py-3 text-[#334155]">{c.etudiant}</td>
                    <td className="px-4 py-3 text-xs text-[#475569]">{c.seance}</td>
                    <td className="px-4 py-3 text-xs">
                      <span className="text-rose-700">{c.ancien_statut}</span>
                      {' → '}
                      <span className="font-semibold text-emerald-700">{c.nouveau_statut}</span>
                    </td>
                    <td className="px-4 py-3 text-xs text-[#334155]">{c.motif}</td>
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
