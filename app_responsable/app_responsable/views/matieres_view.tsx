import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowUpDown,
  FileSpreadsheet,
  FileText,
  Pencil,
  Plus,
  Search,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { apiFetch } from '../../commun/utils/api.ts';
import { exportExcel, exportOfficialPdf, parseSpreadsheetFile } from '../../commun/utils/export.ts';

interface MatiereItem {
  id: number;
  nom: string;
  code: string;
  seances: number;
}

export function MatieresView() {
  const [matieres, setMatieres] = useState<MatiereItem[]>([]);
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState<'nom' | 'code' | 'seances'>('nom');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');
  const [page, setPage] = useState(1);
  const pageSize = 8;
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<MatiereItem | null>(null);
  const [formNom, setFormNom] = useState('');
  const [formCode, setFormCode] = useState('');
  const [saving, setSaving] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<MatiereItem | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const showToast = (type: 'ok' | 'err', text: string) => {
    setToast({ type, text });
    window.setTimeout(() => setToast(null), 4000);
  };

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiFetch<MatiereItem[]>('/api/responsable/matieres');
      setMatieres(data);
    } catch (e) {
      showToast('err', e instanceof Error ? e.message : 'Erreur de chargement.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = matieres.filter(
      (m) => !q || `${m.nom} ${m.code}`.toLowerCase().includes(q),
    );
    list.sort((a, b) => {
      const cmp =
        sortBy === 'seances'
          ? a.seances - b.seances
          : a[sortBy].localeCompare(b[sortBy], 'fr');
      return sortDir === 'asc' ? cmp : -cmp;
    });
    return list;
  }, [matieres, search, sortBy, sortDir]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const paginated = filtered.slice((page - 1) * pageSize, page * pageSize);

  const toggleSort = (col: 'nom' | 'code' | 'seances') => {
    if (sortBy === col) setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    else {
      setSortBy(col);
      setSortDir('asc');
    }
  };

  const openCreate = () => {
    setEditing(null);
    setFormNom('');
    setFormCode('');
    setFormOpen(true);
  };

  const openEdit = (m: MatiereItem) => {
    setEditing(m);
    setFormNom(m.nom);
    setFormCode(m.code);
    setFormOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formNom.trim()) {
      showToast('err', 'Le nom de la matière est obligatoire.');
      return;
    }
    setSaving(true);
    try {
      const payload = { nom: formNom.trim(), code: formCode.trim().toUpperCase() };
      const res = editing
        ? await apiFetch<{ message: string }>(`/api/responsable/matieres/${editing.id}`, {
            method: 'PUT',
            body: JSON.stringify(payload),
          })
        : await apiFetch<{ message: string }>('/api/responsable/matieres', {
            method: 'POST',
            body: JSON.stringify(payload),
          });
      showToast('ok', res.message);
      setFormOpen(false);
      await loadData();
    } catch (err) {
      showToast('err', err instanceof Error ? err.message : 'Erreur lors de la sauvegarde.');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      const res = await apiFetch<{ message: string }>(`/api/responsable/matieres/${deleteTarget.id}`, {
        method: 'DELETE',
      });
      showToast('ok', res.message);
      setDeleteTarget(null);
      await loadData();
    } catch (err) {
      showToast('err', err instanceof Error ? err.message : 'Suppression impossible.');
      setDeleteTarget(null);
    }
  };

  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    try {
      const lignes = await parseSpreadsheetFile(file);
      const res = await apiFetch<{ message: string; ignorees: string[] }>(
        '/api/responsable/matieres/import',
        { method: 'POST', body: JSON.stringify({ lignes }) },
      );
      showToast(
        'ok',
        res.ignorees.length > 0
          ? `${res.message} (${res.ignorees.length} doublon(s) ignoré(s))`
          : res.message,
      );
      await loadData();
    } catch (err) {
      showToast('err', err instanceof Error ? err.message : "Erreur d'import.");
    }
  };

  const handleExportExcel = () => {
    exportExcel(
      'Matières',
      filtered.map((m) => ({
        Code: m.code || '—',
        Matière: m.nom,
        'Séances programmées': m.seances,
      })),
      'matieres_departement.xlsx',
    );
  };

  const handleExportPdf = () => {
    exportOfficialPdf({
      titre: 'Catalogue des matières enseignées',
      periode: 'Année universitaire courante',
      resume: [
        { label: 'Total matières', value: String(filtered.length) },
        {
          label: 'Total séances',
          value: String(filtered.reduce((acc, m) => acc + m.seances, 0)),
        },
      ],
      columns: ['Code', 'Intitulé de la matière', 'Séances / semaine'],
      rows: filtered.map((m) => [m.code || '—', m.nom, m.seances]),
      filename: 'matieres_departement.pdf',
    });
  };

  return (
    <div className="space-y-5">
      {toast && (
        <div
          className={`fixed bottom-5 right-5 z-50 rounded-lg border px-4 py-3 text-sm font-medium shadow-lg ${
            toast.type === 'ok'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border-rose-200 bg-rose-50 text-rose-800'
          }`}
        >
          {toast.text}
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Gestion des matières</h1>
          <p className="text-sm text-[#64748B]">
            Ajoutez, modifiez ou importez les modules académiques du département.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            ref={fileRef}
            type="file"
            accept=".csv,.xlsx,.xls"
            onChange={handleImport}
            className="hidden"
          />
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
          >
            <Upload className="h-4 w-4 text-[#2563EB]" />
            Importer
          </button>
          <button
            type="button"
            onClick={handleExportExcel}
            className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
          >
            <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
            Excel
          </button>
          <button
            type="button"
            onClick={handleExportPdf}
            className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
          >
            <FileText className="h-4 w-4 text-rose-600" />
            PDF
          </button>
          <button
            type="button"
            onClick={openCreate}
            className="flex items-center gap-1.5 rounded-lg bg-[#2563EB] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#1D4ED8]"
          >
            <Plus className="h-4 w-4" />
            Nouvelle matière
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
              placeholder="Rechercher par nom ou code..."
              className="w-full rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] py-2 pl-9 pr-3 text-sm outline-none focus:border-[#2563EB] focus:bg-white"
            />
          </div>
          <span className="text-xs font-medium text-[#64748B] tabular-nums">
            {filtered.length} matière(s)
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-xs font-semibold text-[#475569]">
              <tr>
                <th className="px-5 py-3">
                  <button
                    type="button"
                    onClick={() => toggleSort('code')}
                    className="inline-flex items-center gap-1 hover:text-[#0F172A]"
                  >
                    Code <ArrowUpDown className="h-3.5 w-3.5" />
                  </button>
                </th>
                <th className="px-5 py-3">
                  <button
                    type="button"
                    onClick={() => toggleSort('nom')}
                    className="inline-flex items-center gap-1 hover:text-[#0F172A]"
                  >
                    Intitulé <ArrowUpDown className="h-3.5 w-3.5" />
                  </button>
                </th>
                <th className="px-5 py-3">
                  <button
                    type="button"
                    onClick={() => toggleSort('seances')}
                    className="inline-flex items-center gap-1 hover:text-[#0F172A]"
                  >
                    Séances programmées <ArrowUpDown className="h-3.5 w-3.5" />
                  </button>
                </th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {loading ? (
                <tr>
                  <td colSpan={4} className="px-5 py-10 text-center text-sm text-[#64748B]">
                    Chargement...
                  </td>
                </tr>
              ) : paginated.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-5 py-10 text-center text-sm text-[#64748B]">
                    Aucune matière trouvée.
                  </td>
                </tr>
              ) : (
                paginated.map((m) => (
                  <tr key={m.id} className="hover:bg-[#F8FAFC]">
                    <td className="px-5 py-3 font-mono text-xs font-semibold text-[#2563EB]">
                      {m.code || '—'}
                    </td>
                    <td className="px-5 py-3 font-medium text-[#0F172A]">{m.nom}</td>
                    <td className="px-5 py-3 font-mono text-xs text-[#334155] tabular-nums">
                      {m.seances}
                    </td>
                    <td className="px-5 py-3 text-right">
                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          title="Modifier"
                          onClick={() => openEdit(m)}
                          className="rounded-lg p-1.5 text-[#64748B] hover:bg-[#F1F5F9] hover:text-[#2563EB]"
                        >
                          <Pencil className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          title="Supprimer"
                          onClick={() => setDeleteTarget(m)}
                          className="rounded-lg p-1.5 text-[#64748B] hover:bg-[#FEF2F2] hover:text-[#DC2626]"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {totalPages > 1 && (
          <div className="flex items-center justify-between border-t border-[#E2E8F0] px-5 py-3 text-xs text-[#64748B]">
            <span className="tabular-nums">
              Page {page} sur {totalPages}
            </span>
            <div className="flex gap-1.5">
              <button
                type="button"
                disabled={page === 1}
                onClick={() => setPage((p) => p - 1)}
                className="rounded-lg border border-[#E2E8F0] px-3 py-1 font-medium text-[#334155] disabled:opacity-40"
              >
                Précédent
              </button>
              <button
                type="button"
                disabled={page === totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="rounded-lg border border-[#E2E8F0] px-3 py-1 font-medium text-[#334155] disabled:opacity-40"
              >
                Suivant
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Add / Edit Modal */}
      {formOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0F172A]/45 p-4">
          <div className="w-full max-w-md rounded-xl border border-[#E2E8F0] bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-[#0F172A]">
                {editing ? 'Modifier la matière' : 'Nouvelle matière'}
              </h2>
              <button
                type="button"
                onClick={() => setFormOpen(false)}
                className="rounded-lg p-1 text-[#64748B] hover:bg-[#F1F5F9]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <form onSubmit={handleSave} className="mt-4 space-y-4">
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#334155]">Code module</label>
                <input
                  type="text"
                  value={formCode}
                  onChange={(e) => setFormCode(e.target.value)}
                  placeholder="ex. INF201"
                  className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 font-mono text-sm uppercase outline-none focus:border-[#2563EB]"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#334155]">Intitulé</label>
                <input
                  type="text"
                  value={formNom}
                  onChange={(e) => setFormNom(e.target.value)}
                  placeholder="ex. Systèmes distribués"
                  required
                  className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setFormOpen(false)}
                  className="rounded-lg border border-[#E2E8F0] px-4 py-2 text-sm font-medium text-[#334155]"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1D4ED8] disabled:opacity-50"
                >
                  {saving ? 'Enregistrement...' : editing ? 'Enregistrer' : 'Ajouter'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0F172A]/45 p-4">
          <div className="w-full max-w-sm rounded-xl border border-[#E2E8F0] bg-white p-6 shadow-xl">
            <h2 className="text-lg font-bold text-[#0F172A]">Supprimer la matière</h2>
            <p className="mt-2 text-sm text-[#475569]">
              Confirmer la suppression de <strong>{deleteTarget.nom}</strong> ?
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setDeleteTarget(null)}
                className="rounded-lg border border-[#E2E8F0] px-4 py-2 text-sm font-medium text-[#334155]"
              >
                Annuler
              </button>
              <button
                type="button"
                onClick={handleDelete}
                className="rounded-lg bg-[#DC2626] px-4 py-2 text-sm font-semibold text-white hover:bg-[#B91C1C]"
              >
                Supprimer
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
