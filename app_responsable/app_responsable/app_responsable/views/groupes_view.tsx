import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Download,
  FileSpreadsheet,
  FileText,
  Pencil,
  Plus,
  Search,
  Trash2,
  Upload,
  UserMinus,
  UserPlus,
  Users,
  X,
} from 'lucide-react';
import { apiFetch } from '../../commun/utils/api.ts';
import { exportExcel, exportOfficialPdf, parseSpreadsheetFile } from '../../commun/utils/export.ts';

interface Membre {
  id: number;
  matricule: string;
  nom: string;
  prenom: string;
}

interface GroupeItem {
  id: number;
  nom: string;
  niveau_id: number;
  specialite_id: number;
  niveau: string;
  specialite: string;
  effectif: number;
  membres: Membre[];
  seances: number;
  presents: number;
  retards: number;
  absents: number;
  tauxPresence: number | null;
}

interface RefOption {
  id: number;
  nom: string;
}

interface EtudiantOption {
  id: number;
  matricule: string;
  nom: string;
  prenom: string;
  niveau: string;
  specialite: string;
}

interface MetaData {
  niveaux: RefOption[];
  specialites: RefOption[];
  etudiants: EtudiantOption[];
}

export function GroupesView() {
  const [groupes, setGroupes] = useState<GroupeItem[]>([]);
  const [meta, setMeta] = useState<MetaData>({ niveaux: [], specialites: [], etudiants: [] });
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<GroupeItem | null>(null);
  const [formNom, setFormNom] = useState('');
  const [formNiveau, setFormNiveau] = useState('');
  const [formSpec, setFormSpec] = useState('');
  const [saving, setSaving] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState<GroupeItem | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [addEtudiantId, setAddEtudiantId] = useState('');
  const [memberSearch, setMemberSearch] = useState('');
  const fileRef = useRef<HTMLInputElement>(null);

  const showToast = (type: 'ok' | 'err', text: string) => {
    setToast({ type, text });
    window.setTimeout(() => setToast(null), 4000);
  };

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [g, m] = await Promise.all([
        apiFetch<GroupeItem[]>('/api/responsable/groupes'),
        apiFetch<MetaData>('/api/responsable/meta'),
      ]);
      setGroupes(g);
      setMeta({ niveaux: m.niveaux, specialites: m.specialites, etudiants: m.etudiants });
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
    return groupes.filter(
      (g) =>
        !q ||
        `${g.nom} ${g.niveau} ${g.specialite}`.toLowerCase().includes(q),
    );
  }, [groupes, search]);

  const selectedGroupe = useMemo(
    () => groupes.find((g) => g.id === selectedId) ?? null,
    [groupes, selectedId],
  );

  const availableStudents = useMemo(() => {
    if (!selectedGroupe) return [];
    const inGroup = new Set(selectedGroupe.membres.map((m) => m.id));
    return meta.etudiants.filter((e) => !inGroup.has(e.id));
  }, [meta.etudiants, selectedGroupe]);

  const filteredMembers = useMemo(() => {
    if (!selectedGroupe) return [];
    const q = memberSearch.trim().toLowerCase();
    return selectedGroupe.membres.filter(
      (m) => !q || `${m.matricule} ${m.nom} ${m.prenom}`.toLowerCase().includes(q),
    );
  }, [selectedGroupe, memberSearch]);

  const openCreate = () => {
    setEditing(null);
    setFormNom('');
    setFormNiveau(String(meta.niveaux[0]?.id ?? ''));
    setFormSpec(String(meta.specialites[0]?.id ?? ''));
    setFormOpen(true);
  };

  const openEdit = (g: GroupeItem) => {
    setEditing(g);
    setFormNom(g.nom);
    setFormNiveau(String(g.niveau_id));
    setFormSpec(String(g.specialite_id));
    setFormOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formNom.trim() || !formNiveau || !formSpec) {
      showToast('err', 'Veuillez renseigner le nom, le niveau et la spécialité.');
      return;
    }
    setSaving(true);
    try {
      const payload = {
        nom: formNom.trim(),
        niveau_id: Number(formNiveau),
        specialite_id: Number(formSpec),
      };
      const res = editing
        ? await apiFetch<{ message: string }>(`/api/responsable/groupes/${editing.id}`, {
            method: 'PUT',
            body: JSON.stringify(payload),
          })
        : await apiFetch<{ message: string }>('/api/responsable/groupes', {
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
      const res = await apiFetch<{ message: string }>(`/api/responsable/groupes/${deleteTarget.id}`, {
        method: 'DELETE',
      });
      showToast('ok', res.message);
      if (selectedId === deleteTarget.id) setSelectedId(null);
      setDeleteTarget(null);
      await loadData();
    } catch (err) {
      showToast('err', err instanceof Error ? err.message : 'Suppression impossible.');
      setDeleteTarget(null);
    }
  };

  const handleAddMember = async () => {
    if (!selectedGroupe || !addEtudiantId) return;
    try {
      const res = await apiFetch<{ message: string }>(
        `/api/responsable/groupes/${selectedGroupe.id}/etudiants`,
        { method: 'POST', body: JSON.stringify({ etudiant_id: Number(addEtudiantId) }) },
      );
      showToast('ok', res.message);
      setAddEtudiantId('');
      await loadData();
    } catch (err) {
      showToast('err', err instanceof Error ? err.message : "Ajout impossible.");
    }
  };

  const handleRemoveMember = async (etudiantId: number) => {
    if (!selectedGroupe) return;
    try {
      const res = await apiFetch<{ message: string }>(
        `/api/responsable/groupes/${selectedGroupe.id}/etudiants/${etudiantId}`,
        { method: 'DELETE' },
      );
      showToast('ok', res.message);
      await loadData();
    } catch (err) {
      showToast('err', err instanceof Error ? err.message : 'Retrait impossible.');
    }
  };

  const handleImportFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file || !selectedGroupe) return;
    try {
      const lignes = await parseSpreadsheetFile(file);
      const res = await apiFetch<{ message: string; erreurs: string[] }>(
        `/api/responsable/groupes/${selectedGroupe.id}/import`,
        { method: 'POST', body: JSON.stringify({ lignes }) },
      );
      showToast(
        res.erreurs.length > 0 ? 'err' : 'ok',
        res.erreurs.length > 0 ? `${res.message} (${res.erreurs[0]})` : res.message,
      );
      await loadData();
    } catch (err) {
      showToast('err', err instanceof Error ? err.message : "Erreur d'import.");
    }
  };

  const exportGroupesExcel = () => {
    exportExcel(
      'Groupes',
      filtered.map((g) => ({
        Groupe: g.nom,
        Niveau: g.niveau,
        Spécialité: g.specialite,
        Effectif: g.effectif,
        Séances: g.seances,
        Présents: g.presents,
        Retards: g.retards,
        Absents: g.absents,
        'Taux (%)': g.tauxPresence ?? '—',
      })),
      'groupes_departement.xlsx',
    );
  };

  const exportSelectedMembersExcel = (g: GroupeItem) => {
    exportExcel(
      g.nom,
      g.membres.map((m) => ({
        Matricule: m.matricule,
        Nom: m.nom,
        Prénom: m.prenom,
        Groupe: g.nom,
        Niveau: g.niveau,
        Spécialité: g.specialite,
      })),
      `liste_${g.nom.replace(/\s+/g, '_')}.xlsx`,
    );
  };

  const exportSelectedMembersPdf = (g: GroupeItem) => {
    exportOfficialPdf({
      titre: `Liste des étudiants — ${g.nom}`,
      periode: `${g.niveau} · ${g.specialite}`,
      resume: [
        { label: 'Effectif', value: String(g.effectif) },
        { label: 'Séances', value: String(g.seances) },
        { label: 'Taux présence', value: g.tauxPresence !== null ? `${g.tauxPresence}%` : '—' },
        { label: 'Absences', value: String(g.absents) },
      ],
      columns: ['Matricule', 'Nom', 'Prénom'],
      rows: g.membres.map((m) => [m.matricule, m.nom, m.prenom]),
      filename: `liste_${g.nom.replace(/\s+/g, '_')}.pdf`,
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

      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#0F172A]">Groupes &amp; listes d&apos;étudiants</h1>
          <p className="text-sm text-[#64748B]">
            Gérez les groupes pédagogiques, leurs effectifs, les imports CSV/Excel et leurs statistiques.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={exportGroupesExcel}
            className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
          >
            <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
            Exporter Excel
          </button>
          <button
            type="button"
            onClick={openCreate}
            className="flex items-center gap-1.5 rounded-lg bg-[#2563EB] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#1D4ED8]"
          >
            <Plus className="h-4 w-4" />
            Nouveau groupe
          </button>
        </div>
      </div>

      {/* Search bar */}
      <div className="flex items-center gap-3 rounded-xl border border-[#E2E8F0] bg-white p-3">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#94A3B8]" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Rechercher un groupe, un niveau ou une spécialité..."
            className="w-full rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] py-2 pl-9 pr-3 text-sm text-[#0F172A] outline-none focus:border-[#2563EB] focus:bg-white"
          />
        </div>
        <span className="text-xs font-medium text-[#64748B] tabular-nums">
          {filtered.length} groupe(s)
        </span>
      </div>

      {/* Cards Grid */}
      {loading ? (
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-10 text-center text-sm text-[#64748B]">
          Chargement des groupes...
        </div>
      ) : filtered.length === 0 ? (
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-10 text-center text-sm text-[#64748B]">
          Aucun groupe trouvé.
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((g) => {
            const rate = g.tauxPresence ?? 0;
            const barColor =
              g.tauxPresence === null
                ? 'bg-slate-200'
                : rate >= 80
                  ? 'bg-emerald-500'
                  : rate >= 60
                    ? 'bg-amber-500'
                    : 'bg-rose-500';
            return (
              <div
                key={g.id}
                className="flex flex-col rounded-xl border border-[#E2E8F0] bg-white p-5 transition hover:border-[#CBD5E1]"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="truncate text-base font-bold text-[#0F172A]">{g.nom}</h3>
                    <p className="mt-0.5 text-xs text-[#64748B]">
                      {g.niveau} · {g.specialite}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-1">
                    <button
                      type="button"
                      title="Modifier"
                      onClick={() => openEdit(g)}
                      className="rounded-lg p-1.5 text-[#64748B] hover:bg-[#F1F5F9] hover:text-[#2563EB]"
                    >
                      <Pencil className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      title="Supprimer"
                      onClick={() => setDeleteTarget(g)}
                      className="rounded-lg p-1.5 text-[#64748B] hover:bg-[#FEF2F2] hover:text-[#DC2626]"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                <div className="mt-4 grid grid-cols-3 gap-2 rounded-lg bg-[#F8FAFC] p-3 text-center">
                  <div>
                    <p className="font-mono text-lg font-bold text-[#0F172A] tabular-nums">{g.effectif}</p>
                    <p className="text-[11px] text-[#64748B]">Étudiants</p>
                  </div>
                  <div>
                    <p className="font-mono text-lg font-bold text-[#0F172A] tabular-nums">{g.seances}</p>
                    <p className="text-[11px] text-[#64748B]">Séances</p>
                  </div>
                  <div>
                    <p className="font-mono text-lg font-bold text-[#0F172A] tabular-nums">
                      {g.tauxPresence !== null ? `${g.tauxPresence}%` : '—'}
                    </p>
                    <p className="text-[11px] text-[#64748B]">Présence</p>
                  </div>
                </div>

                <div className="mt-3">
                  <div className="mb-1 flex justify-between text-[11px] text-[#64748B] tabular-nums">
                    <span>P : {g.presents}</span>
                    <span>R : {g.retards}</span>
                    <span>A : {g.absents}</span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
                    <div className={`h-full rounded-full ${barColor}`} style={{ width: `${g.tauxPresence ?? 0}%` }} />
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    setSelectedId(g.id);
                    setMemberSearch('');
                    setAddEtudiantId('');
                  }}
                  className="mt-4 flex w-full items-center justify-center gap-2 rounded-lg border border-[#E2E8F0] bg-white py-2 text-xs font-semibold text-[#0F172A] hover:border-[#2563EB] hover:text-[#2563EB]"
                >
                  <Users className="h-4 w-4" />
                  Gérer la liste ({g.effectif})
                </button>
              </div>
            );
          })}
        </div>
      )}

      {/* Create / Edit Group Modal */}
      {formOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0F172A]/45 p-4">
          <div className="w-full max-w-md rounded-xl border border-[#E2E8F0] bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-[#0F172A]">
                {editing ? 'Modifier le groupe' : 'Nouveau groupe'}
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
                <label className="mb-1 block text-xs font-semibold text-[#334155]">Nom du groupe</label>
                <input
                  type="text"
                  value={formNom}
                  onChange={(e) => setFormNom(e.target.value)}
                  placeholder="ex. M2 SI - G1"
                  required
                  className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#334155]">Niveau</label>
                  <select
                    value={formNiveau}
                    onChange={(e) => setFormNiveau(e.target.value)}
                    required
                    className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
                  >
                    {meta.niveaux.map((n) => (
                      <option key={n.id} value={n.id}>
                        {n.nom}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#334155]">Spécialité</label>
                  <select
                    value={formSpec}
                    onChange={(e) => setFormSpec(e.target.value)}
                    required
                    className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
                  >
                    {meta.specialites.map((sp) => (
                      <option key={sp.id} value={sp.id}>
                        {sp.nom}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setFormOpen(false)}
                  className="rounded-lg border border-[#E2E8F0] px-4 py-2 text-sm font-medium text-[#334155] hover:bg-[#F8FAFC]"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1D4ED8] disabled:opacity-50"
                >
                  {saving ? 'Enregistrement...' : editing ? 'Enregistrer' : 'Créer'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Delete Confirm */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0F172A]/45 p-4">
          <div className="w-full max-w-sm rounded-xl border border-[#E2E8F0] bg-white p-6 shadow-xl">
            <h2 className="text-lg font-bold text-[#0F172A]">Supprimer le groupe</h2>
            <p className="mt-2 text-sm text-[#475569]">
              Voulez-vous vraiment supprimer le groupe <strong>{deleteTarget.nom}</strong> ?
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

      {/* Members Drawer Modal */}
      {selectedGroupe && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0F172A]/45 p-4">
          <div className="flex max-h-[88vh] w-full max-w-3xl flex-col rounded-xl border border-[#E2E8F0] bg-white shadow-2xl">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2E8F0] px-6 py-4">
              <div>
                <h2 className="text-lg font-bold text-[#0F172A]">{selectedGroupe.nom}</h2>
                <p className="text-xs text-[#64748B]">
                  {selectedGroupe.niveau} · {selectedGroupe.specialite} · {selectedGroupe.effectif} étudiant(s)
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <input
                  ref={fileRef}
                  type="file"
                  accept=".csv,.xlsx,.xls"
                  onChange={handleImportFile}
                  className="hidden"
                />
                <button
                  type="button"
                  onClick={() => fileRef.current?.click()}
                  title="Importer un CSV/Excel contenant une colonne matricule"
                  className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] px-2.5 py-1.5 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
                >
                  <Upload className="h-3.5 w-3.5" />
                  Importer
                </button>
                <button
                  type="button"
                  onClick={() => exportSelectedMembersExcel(selectedGroupe)}
                  className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] px-2.5 py-1.5 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
                >
                  <Download className="h-3.5 w-3.5" />
                  Excel
                </button>
                <button
                  type="button"
                  onClick={() => exportSelectedMembersPdf(selectedGroupe)}
                  className="flex items-center gap-1.5 rounded-lg border border-[#E2E8F0] px-2.5 py-1.5 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]"
                >
                  <FileText className="h-3.5 w-3.5" />
                  PDF
                </button>
                <button
                  type="button"
                  onClick={() => setSelectedId(null)}
                  className="rounded-lg p-1.5 text-[#64748B] hover:bg-[#F1F5F9]"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
            </div>

            <div className="space-y-4 overflow-y-auto p-6">
              {/* Add member row */}
              <div className="flex flex-col gap-2 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 sm:flex-row">
                <select
                  value={addEtudiantId}
                  onChange={(e) => setAddEtudiantId(e.target.value)}
                  className="flex-1 rounded-lg border border-[#CBD5E1] bg-white px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
                >
                  <option value="">Sélectionner un étudiant à ajouter...</option>
                  {availableStudents.map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.matricule} — {e.prenom} {e.nom}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  disabled={!addEtudiantId}
                  onClick={handleAddMember}
                  className="flex items-center justify-center gap-1.5 rounded-lg bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white hover:bg-[#1D4ED8] disabled:opacity-40"
                >
                  <UserPlus className="h-4 w-4" />
                  Ajouter
                </button>
              </div>

              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#94A3B8]" />
                <input
                  type="text"
                  value={memberSearch}
                  onChange={(e) => setMemberSearch(e.target.value)}
                  placeholder="Filtrer les membres par nom ou matricule..."
                  className="w-full rounded-lg border border-[#E2E8F0] py-2 pl-9 pr-3 text-sm outline-none focus:border-[#2563EB]"
                />
              </div>

              <div className="overflow-x-auto rounded-lg border border-[#E2E8F0]">
                <table className="w-full text-left text-sm">
                  <thead className="bg-[#F8FAFC] text-xs font-semibold text-[#475569]">
                    <tr>
                      <th className="px-4 py-2.5">Matricule</th>
                      <th className="px-4 py-2.5">Nom</th>
                      <th className="px-4 py-2.5">Prénom</th>
                      <th className="px-4 py-2.5 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0]">
                    {filteredMembers.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="px-4 py-8 text-center text-xs text-[#64748B]">
                          Aucun étudiant dans cette liste.
                        </td>
                      </tr>
                    ) : (
                      filteredMembers.map((m) => (
                        <tr key={m.id} className="hover:bg-[#F8FAFC]">
                          <td className="px-4 py-2.5 font-mono text-xs text-[#334155]">{m.matricule}</td>
                          <td className="px-4 py-2.5 font-medium text-[#0F172A]">{m.nom}</td>
                          <td className="px-4 py-2.5 text-[#334155]">{m.prenom}</td>
                          <td className="px-4 py-2.5 text-right">
                            <button
                              type="button"
                              onClick={() => handleRemoveMember(m.id)}
                              className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-[#DC2626] hover:bg-[#FEF2F2]"
                            >
                              <UserMinus className="h-3.5 w-3.5" />
                              Retirer
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
              <p className="text-[11px] text-[#64748B]">
                Import CSV/Excel attendu : une colonne nommée <span className="font-mono">matricule</span> correspondant à des étudiants existants.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
