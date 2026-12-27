import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  Download,
  FileSpreadsheet,
  Pencil,
  Plus,
  Trash2,
  Upload,
  X,
  XCircle,
} from 'lucide-react';
import { apiFetch } from '../../commun/utils/api.ts';
import { exportExcel, exportOfficialPdf, parseSpreadsheetFile } from '../../commun/utils/export.ts';

interface Meta {
  niveaux: Array<{ id: number; nom: string }>;
  matieres: Array<{ id: number; nom: string }>;
  salles: Array<{ id: number; nom: string }>;
  typesSeance: Array<{ id: number; valeur: string }>;
  jours: string[];
  groupes: Array<{ id: number; nom: string; niveau: string; specialite: string; niveau_id: number }>;
  enseignants: Array<{ id: number; nom: string }>;
}

interface SeanceItem {
  id: number;
  jour: string;
  heure_debut: string;
  heure_fin: string;
  enseignant_id: number;
  matiere_id: number;
  salle_id: number;
  type_id: number;
  liste_id: number;
  matiere: string;
  type: string;
  enseignant: string;
  salle: string;
  groupe: string;
  niveau_id: number | null;
  niveau: string;
}

const SLOTS = ['08:00', '09:40', '11:20', '13:00', '14:40'];

const COURSE_COLORS: Record<string, { bg: string; border: string; text: string; label: string }> = {
  COUR: { bg: 'bg-[#EFF6FF]', border: 'border-[#93C5FD]', text: 'text-[#1E40AF]', label: 'Cours' },
  TD: { bg: 'bg-[#FFFBEB]', border: 'border-[#FCD34D]', text: 'text-[#92400E]', label: 'TD' },
  TP: { bg: 'bg-[#ECFDF5]', border: 'border-[#6EE7B7]', text: 'text-[#065F46]', label: 'TP' },
};

type ViewMode = 'semaine' | 'jour' | 'mois' | 'groupe' | 'enseignant' | 'salle';

export function EmploiDuTempsResponsable() {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [seances, setSeances] = useState<SeanceItem[]>([]);
  const [conflicts, setConflicts] = useState<Array<{ a: number; b: number; reason: string }>>([]);
  const [viewMode, setViewMode] = useState<ViewMode>('semaine');
  const [selectedDay, setSelectedDay] = useState('Dimanche');

  // Filters
  const [filterMatiere, setFilterMatiere] = useState('');
  const [filterGroupe, setFilterGroupe] = useState('');
  const [filterNiveau, setFilterNiveau] = useState('');
  const [filterEns, setFilterEns] = useState('');
  const [filterSalle, setFilterSalle] = useState('');

  // Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<SeanceItem | null>(null);
  const [form, setForm] = useState({
    jour: 'Dimanche',
    heure_debut: '08:00',
    heure_fin: '09:30',
    matiere_id: '',
    type_id: '',
    enseignant_id: '',
    salle_id: '',
    liste_id: '',
  });
  const [banner, setBanner] = useState<{ text: string; ok: boolean } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const loadMeta = useCallback(async () => {
    const m = await apiFetch<Meta>('/api/responsable/meta');
    setMeta(m);
  }, []);

  const loadSeances = useCallback(async () => {
    const p = new URLSearchParams();
    if (filterMatiere) p.set('matiere_id', filterMatiere);
    if (filterGroupe) p.set('groupe_id', filterGroupe);
    if (filterNiveau) p.set('niveau_id', filterNiveau);
    if (filterEns) p.set('enseignant_id', filterEns);
    if (filterSalle) p.set('salle_id', filterSalle);
    const data = await apiFetch<{ seances: SeanceItem[]; conflicts: Array<{ a: number; b: number; reason: string }> }>(
      `/api/responsable/seances?${p.toString()}`,
    );
    setSeances(data.seances);
    setConflicts(data.conflicts);
  }, [filterMatiere, filterGroupe, filterNiveau, filterEns, filterSalle]);

  useEffect(() => {
    loadMeta();
  }, [loadMeta]);

  useEffect(() => {
    loadSeances();
  }, [loadSeances]);

  const conflictIds = useMemo(() => {
    const set = new Set<number>();
    for (const c of conflicts) {
      set.add(c.a);
      set.add(c.b);
    }
    return set;
  }, [conflicts]);

  const openCreate = (presetDay?: string, presetStart?: string) => {
    setEditing(null);
    const endMap: Record<string, string> = {
      '08:00': '09:30',
      '09:40': '11:10',
      '11:20': '12:50',
      '13:00': '14:30',
      '14:40': '16:10',
    };
    const debut = presetStart ?? '08:00';
    setForm({
      jour: presetDay ?? 'Dimanche',
      heure_debut: debut,
      heure_fin: endMap[debut] ?? '09:30',
      matiere_id: String(meta?.matieres[0]?.id ?? ''),
      type_id: String(meta?.typesSeance[0]?.id ?? ''),
      enseignant_id: String(meta?.enseignants[0]?.id ?? ''),
      salle_id: String(meta?.salles[0]?.id ?? ''),
      liste_id: String(meta?.groupes[0]?.id ?? ''),
    });
    setModalOpen(true);
  };

  const openEdit = (sc: SeanceItem) => {
    setEditing(sc);
    setForm({
      jour: sc.jour,
      heure_debut: sc.heure_debut,
      heure_fin: sc.heure_fin,
      matiere_id: String(sc.matiere_id),
      type_id: String(sc.type_id),
      enseignant_id: String(sc.enseignant_id),
      salle_id: String(sc.salle_id),
      liste_id: String(sc.liste_id),
    });
    setModalOpen(true);
  };

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    try {
      const payload = {
        ...form,
        matiere_id: Number(form.matiere_id),
        type_id: Number(form.type_id),
        enseignant_id: Number(form.enseignant_id),
        salle_id: Number(form.salle_id),
        liste_id: Number(form.liste_id),
      };
      const res = editing
        ? await apiFetch<{ message: string }>(`/api/responsable/seances/${editing.id}`, {
            method: 'PUT',
            body: JSON.stringify(payload),
          })
        : await apiFetch<{ message: string }>('/api/responsable/seances', {
            method: 'POST',
            body: JSON.stringify(payload),
          });
      setBanner({ text: res.message, ok: true });
      setModalOpen(false);
      loadSeances();
    } catch (err) {
      setBanner({ text: err instanceof Error ? err.message : 'Erreur', ok: false });
    }
  };

  const handleDelete = async (id: number) => {
    try {
      const res = await apiFetch<{ message: string }>(`/api/responsable/seances/${id}`, { method: 'DELETE' });
      setBanner({ text: res.message, ok: true });
      setModalOpen(false);
      loadSeances();
    } catch (err) {
      setBanner({ text: err instanceof Error ? err.message : 'Erreur', ok: false });
    }
  };

  const handleDuplicate = async (sc: SeanceItem) => {
    const days = meta?.jours ?? ['Dimanche', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Samedi'];
    const nextDay = days[(days.indexOf(sc.jour) + 1) % days.length];
    try {
      const res = await apiFetch<{ message: string }>(`/api/responsable/seances/${sc.id}/duplicate`, {
        method: 'POST',
        body: JSON.stringify({ jour: nextDay }),
      });
      setBanner({ text: `${res.message} (placée le ${nextDay})`, ok: true });
      loadSeances();
    } catch (err) {
      setBanner({ text: err instanceof Error ? err.message : 'Conflit lors de la duplication', ok: false });
    }
  };

  const handleImport = async (file: File) => {
    try {
      const lignes = await parseSpreadsheetFile(file);
      const res = await apiFetch<{ message: string; erreurs: string[] }>('/api/responsable/seances/import', {
        method: 'POST',
        body: JSON.stringify({ lignes }),
      });
      const detail = res.erreurs.length > 0 ? `\n${res.erreurs.slice(0, 5).join('\n')}` : '';
      setBanner({ text: `${res.message}${detail}`, ok: res.erreurs.length === 0 });
      loadSeances();
    } catch (err) {
      setBanner({ text: err instanceof Error ? err.message : 'Import échoué', ok: false });
    }
  };

  const handleExportPdf = () => {
    exportOfficialPdf({
      titre: 'Emploi du temps du département',
      periode: 'Semestre en cours',
      resume: [
        { label: 'Total séances', value: String(seances.length) },
        { label: 'Conflits détectés', value: String(conflicts.length) },
      ],
      columns: ['Jour', 'Horaire', 'Matière', 'Type', 'Enseignant', 'Groupe', 'Salle'],
      rows: seances.map((s) => [
        s.jour,
        `${s.heure_debut} – ${s.heure_fin}`,
        s.matiere,
        s.type === 'COUR' ? 'Cours' : s.type,
        s.enseignant,
        s.groupe,
        s.salle,
      ]),
      filename: 'emploi_du_temps_fsei.pdf',
    });
  };

  const handleExportExcel = () => {
    exportExcel(
      'Emploi du temps',
      seances.map((s) => ({
        Jour: s.jour,
        Début: s.heure_debut,
        Fin: s.heure_fin,
        Matière: s.matiere,
        Type: s.type === 'COUR' ? 'Cours' : s.type,
        Enseignant: s.enseignant,
        Groupe: s.groupe,
        Salle: s.salle,
      })),
      'emploi_du_temps_fsei.xlsx',
    );
  };

  const days = meta?.jours ?? ['Dimanche', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Samedi'];
  const groupedEntities = useMemo(() => {
    if (viewMode === 'groupe') return (meta?.groupes ?? []).map((g) => ({ key: g.id, label: g.nom, items: seances.filter((s) => s.liste_id === g.id) }));
    if (viewMode === 'enseignant') return (meta?.enseignants ?? []).map((e) => ({ key: e.id, label: e.nom, items: seances.filter((s) => s.enseignant_id === e.id) }));
    if (viewMode === 'salle') return (meta?.salles ?? []).map((sl) => ({ key: sl.id, label: sl.nom, items: seances.filter((s) => s.salle_id === sl.id) }));
    return [];
  }, [viewMode, meta, seances]);

  const todayJs = ['Dimanche', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi'][new Date().getDay()];
  const seancesAujourdhui = seances.filter((s) => s.jour === (days.includes(todayJs) ? todayJs : selectedDay));

  return (
    <div className="mx-auto max-w-[1440px] space-y-5 pb-8">
      {/* Header Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[22px] font-bold text-[#0F172A]">Emploi du temps</h1>
          <p className="text-[13px] text-[#64748B]">
            Planification visuelle · {seances.length} séance(s) · Détection automatique des conflits (salle, enseignant, groupe)
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx,.xls"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) handleImport(f);
              e.target.value = '';
            }}
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="flex h-9 items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 text-[13px] font-medium text-[#334155] hover:bg-[#F8FAFC] whitespace-nowrap"
          >
            <Upload className="h-3.5 w-3.5" /> Importer CSV/Excel
          </button>
          <button
            type="button"
            onClick={handleExportExcel}
            className="flex h-9 items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 text-[13px] font-medium text-[#334155] hover:bg-[#F8FAFC] whitespace-nowrap"
          >
            <FileSpreadsheet className="h-3.5 w-3.5 text-[#16A34A]" /> Excel
          </button>
          <button
            type="button"
            onClick={handleExportPdf}
            className="flex h-9 items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3 text-[13px] font-medium text-[#334155] hover:bg-[#F8FAFC] whitespace-nowrap"
          >
            <Download className="h-3.5 w-3.5 text-[#2563EB]" /> PDF
          </button>
          <button
            type="button"
            onClick={() => openCreate()}
            className="flex h-9 items-center gap-1.5 rounded-lg bg-[#2563EB] px-4 text-[13px] font-semibold text-white hover:bg-[#1D4ED8] whitespace-nowrap"
          >
            <Plus className="h-4 w-4" /> Nouvelle séance
          </button>
        </div>
      </div>

      {/* Feedback Banner */}
      {banner && (
        <div
          className={`flex items-start justify-between gap-3 rounded-xl border px-4 py-3 text-sm ${
            banner.ok
              ? 'border-[#86EFAC] bg-[#F0FDF4] text-[#166534]'
              : 'border-[#FCA5A5] bg-[#FEF2F2] text-[#991B1B]'
          }`}
        >
          <div className="flex items-start gap-2">
            {banner.ok ? <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" /> : <XCircle className="mt-0.5 h-4 w-4 shrink-0" />}
            <span className="whitespace-pre-line">{banner.text}</span>
          </div>
          <button type="button" onClick={() => setBanner(null)} className="text-xs underline">
            Fermer
          </button>
        </div>
      )}

      {conflicts.length > 0 && (
        <div className="flex items-center gap-2 rounded-xl border border-[#FCD34D] bg-[#FFFBEB] px-4 py-2.5 text-sm text-[#92400E]">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{conflicts.length} conflit(s) de programmation détecté(s) dans l&apos;emploi du temps.</span>
        </div>
      )}

      {/* View Switcher + Filters */}
      <div className="flex flex-col gap-3 rounded-xl border border-[#E2E8F0] bg-white p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1 rounded-lg bg-[#F1F5F9] p-1">
            {(
              [
                ['semaine', 'Semaine'],
                ['jour', 'Jour'],
                ['mois', 'Mois'],
                ['groupe', 'Par groupe'],
                ['enseignant', 'Par enseignant'],
                ['salle', 'Par salle'],
              ] as const
            ).map(([k, label]) => (
              <button
                key={k}
                type="button"
                onClick={() => setViewMode(k)}
                className={`rounded-md px-3 py-1.5 text-[12.5px] font-semibold transition whitespace-nowrap ${
                  viewMode === k ? 'bg-white text-[#0F172A] shadow-sm' : 'text-[#64748B] hover:text-[#0F172A]'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-4 text-[12px] font-medium">
            <span className="flex items-center gap-1.5 text-[#1E40AF]">
              <span className="h-2.5 w-2.5 rounded-sm bg-[#2563EB]" /> Cours
            </span>
            <span className="flex items-center gap-1.5 text-[#92400E]">
              <span className="h-2.5 w-2.5 rounded-sm bg-[#F59E0B]" /> TD
            </span>
            <span className="flex items-center gap-1.5 text-[#065F46]">
              <span className="h-2.5 w-2.5 rounded-sm bg-[#10B981]" /> TP
            </span>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-5">
          <select value={filterMatiere} onChange={(e) => setFilterMatiere(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-[13px]">
            <option value="">Toutes matières</option>
            {meta?.matieres.map((m) => <option key={m.id} value={m.id}>{m.nom}</option>)}
          </select>
          <select value={filterGroupe} onChange={(e) => setFilterGroupe(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-[13px]">
            <option value="">Tous groupes</option>
            {meta?.groupes.map((g) => <option key={g.id} value={g.id}>{g.nom}</option>)}
          </select>
          <select value={filterNiveau} onChange={(e) => setFilterNiveau(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-[13px]">
            <option value="">Tous niveaux</option>
            {meta?.niveaux.map((n) => <option key={n.id} value={n.id}>{n.nom}</option>)}
          </select>
          <select value={filterEns} onChange={(e) => setFilterEns(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-[13px]">
            <option value="">Tous enseignants</option>
            {meta?.enseignants.map((e) => <option key={e.id} value={e.id}>{e.nom}</option>)}
          </select>
          <select value={filterSalle} onChange={(e) => setFilterSalle(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-[13px]">
            <option value="">Toutes salles</option>
            {meta?.salles.map((s) => <option key={s.id} value={s.id}>{s.nom}</option>)}
          </select>
        </div>
      </div>

      {/* Main Content Grid (Timetable + Today side panel inspired by Class Optima) */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <div className="xl:col-span-9">
          {viewMode === 'semaine' && (
            <div className="overflow-x-auto rounded-xl border border-[#E2E8F0] bg-white">
              <table className="w-full min-w-[820px] border-collapse">
                <thead>
                  <tr className="border-b border-[#E2E8F0] bg-[#F8FAFC]">
                    <th className="w-24 px-3 py-3 text-left text-[12px] font-semibold text-[#64748B]">Créneau</th>
                    {days.map((d) => (
                      <th key={d} className="border-l border-[#E2E8F0] px-3 py-3 text-center text-[13px] font-semibold text-[#0F172A]">
                        {d}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {SLOTS.map((slot) => (
                    <tr key={slot} className="border-b border-[#F1F5F9] align-top">
                      <td className="px-3 py-3 font-mono text-[12px] font-medium text-[#64748B] tabular-nums">
                        {slot}
                      </td>
                      {days.map((d) => {
                        const cellItems = seances.filter((s) => s.jour === d && s.heure_debut === slot);
                        return (
                          <td key={d} className="min-h-[100px] border-l border-[#E2E8F0] p-1.5">
                            <div className="space-y-1.5">
                              {cellItems.map((sc) => {
                                const c = COURSE_COLORS[sc.type] ?? COURSE_COLORS.COUR;
                                const hasConflict = conflictIds.has(sc.id);
                                return (
                                  <div
                                    key={sc.id}
                                    onClick={() => openEdit(sc)}
                                    className={`cursor-pointer rounded-lg border p-2 text-left transition hover:shadow-sm ${c.bg} ${
                                      hasConflict ? 'border-[#DC2626] ring-1 ring-[#DC2626]' : c.border
                                    }`}
                                  >
                                    <div className="flex items-start justify-between gap-1">
                                      <p className={`text-[12px] font-bold leading-tight ${c.text}`}>
                                        {sc.matiere}
                                      </p>
                                      <span className={`text-[10px] font-semibold ${c.text}`}>
                                        {c.label}
                                      </span>
                                    </div>
                                    <p className="mt-1 text-[11px] text-[#334155]">{sc.groupe}</p>
                                    <p className="text-[11px] text-[#64748B]">
                                      {sc.salle} · {sc.enseignant}
                                    </p>
                                    <p className="mt-1 font-mono text-[10.5px] text-[#64748B] tabular-nums">
                                      {sc.heure_debut}–{sc.heure_fin}
                                    </p>
                                  </div>
                                );
                              })}
                              {cellItems.length === 0 && (
                                <button
                                  type="button"
                                  onClick={() => openCreate(d, slot)}
                                  className="flex h-[74px] w-full items-center justify-center rounded-lg border border-dashed border-transparent text-[#94A3B8] transition hover:border-[#CBD5E1] hover:bg-[#F8FAFC] hover:text-[#2563EB]"
                                  title={`Ajouter une séance le ${d} à ${slot}`}
                                >
                                  <Plus className="h-4 w-4" />
                                </button>
                              )}
                            </div>
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {viewMode === 'jour' && (
            <div className="rounded-xl border border-[#E2E8F0] bg-white p-5">
              <div className="mb-4 flex flex-wrap gap-1.5">
                {days.map((d) => (
                  <button
                    key={d}
                    type="button"
                    onClick={() => setSelectedDay(d)}
                    className={`rounded-lg px-3 py-1.5 text-[13px] font-semibold ${
                      selectedDay === d ? 'bg-[#2563EB] text-white' : 'bg-[#F1F5F9] text-[#475569] hover:bg-[#E2E8F0]'
                    }`}
                  >
                    {d}
                  </button>
                ))}
              </div>
              <div className="space-y-2.5">
                {seances.filter((s) => s.jour === selectedDay).length === 0 ? (
                  <p className="py-10 text-center text-sm text-[#64748B]">Aucune séance ce jour.</p>
                ) : (
                  seances
                    .filter((s) => s.jour === selectedDay)
                    .map((sc) => {
                      const c = COURSE_COLORS[sc.type] ?? COURSE_COLORS.COUR;
                      return (
                        <div key={sc.id} className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4 ${c.bg} ${c.border}`}>
                          <div>
                            <p className={`text-[15px] font-bold ${c.text}`}>
                              {sc.matiere} ({c.label})
                            </p>
                            <p className="mt-0.5 text-[13px] text-[#334155]">
                              {sc.groupe} · {sc.enseignant} · Salle {sc.salle}
                            </p>
                          </div>
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-[13px] font-semibold text-[#0F172A] tabular-nums">
                              {sc.heure_debut} – {sc.heure_fin}
                            </span>
                            <button type="button" onClick={() => handleDuplicate(sc)} title="Dupliquer" className="rounded-lg bg-white p-1.5 text-[#475569] hover:text-[#2563EB]">
                              <Copy className="h-4 w-4" />
                            </button>
                            <button type="button" onClick={() => openEdit(sc)} title="Modifier" className="rounded-lg bg-white p-1.5 text-[#475569] hover:text-[#2563EB]">
                              <Pencil className="h-4 w-4" />
                            </button>
                            <button type="button" onClick={() => handleDelete(sc.id)} title="Supprimer" className="rounded-lg bg-white p-1.5 text-[#DC2626] hover:bg-[#FEF2F2]">
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </div>
                        </div>
                      );
                    })
                )}
              </div>
            </div>
          )}

          {viewMode === 'mois' && (
            <div className="rounded-xl border border-[#E2E8F0] bg-white p-5">
              <h3 className="mb-3 text-[15px] font-bold text-[#0F172A]">Aperçu mensuel des séances récurrentes</h3>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
                {days.map((d) => {
                  const list = seances.filter((s) => s.jour === d);
                  return (
                    <div key={d} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                      <p className="text-[13px] font-bold text-[#0F172A]">{d}</p>
                      <p className="mt-0.5 text-[11.5px] text-[#64748B]">{list.length} séance(s)/sem.</p>
                      <div className="mt-2 space-y-1">
                        {list.map((sc) => {
                          const c = COURSE_COLORS[sc.type] ?? COURSE_COLORS.COUR;
                          return (
                            <button
                              key={sc.id}
                              type="button"
                              onClick={() => openEdit(sc)}
                              className={`block w-full truncate rounded border px-1.5 py-1 text-left text-[11px] font-medium ${c.bg} ${c.border} ${c.text}`}
                            >
                              {sc.heure_debut} {sc.matiere}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {(viewMode === 'groupe' || viewMode === 'enseignant' || viewMode === 'salle') && (
            <div className="space-y-4">
              {groupedEntities.map((g) => (
                <div key={g.key} className="rounded-xl border border-[#E2E8F0] bg-white p-5">
                  <div className="mb-3 flex items-center justify-between">
                    <h3 className="text-[15px] font-bold text-[#0F172A]">{g.label}</h3>
                    <span className="text-[12px] text-[#64748B]">{g.items.length} séance(s)</span>
                  </div>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
                    {g.items.map((sc) => {
                      const c = COURSE_COLORS[sc.type] ?? COURSE_COLORS.COUR;
                      return (
                        <button
                          key={sc.id}
                          type="button"
                          onClick={() => openEdit(sc)}
                          className={`rounded-lg border p-3 text-left ${c.bg} ${c.border}`}
                        >
                          <p className={`text-[13px] font-bold ${c.text}`}>{sc.matiere} ({c.label})</p>
                          <p className="mt-0.5 text-[12px] text-[#334155]">
                            {sc.jour} · {sc.heure_debut}–{sc.heure_fin}
                          </p>
                          <p className="text-[11.5px] text-[#64748B]">
                            {sc.groupe} · {sc.salle} · {sc.enseignant}
                          </p>
                        </button>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right Panel: Today's Sessions */}
        <aside className="space-y-4 xl:col-span-3">
          <div className="rounded-xl border border-[#E2E8F0] bg-white p-5">
            <h3 className="text-[14px] font-bold text-[#0F172A]">Séances du jour</h3>
            <p className="text-[12px] text-[#64748B]">{days.includes(todayJs) ? todayJs : selectedDay}</p>
            <div className="mt-3 space-y-2.5">
              {seancesAujourdhui.map((sc) => {
                const c = COURSE_COLORS[sc.type] ?? COURSE_COLORS.COUR;
                return (
                  <button
                    key={sc.id}
                    type="button"
                    onClick={() => openEdit(sc)}
                    className={`block w-full rounded-lg border p-3 text-left ${c.bg} ${c.border}`}
                  >
                    <p className={`text-[12.5px] font-bold ${c.text}`}>{sc.matiere}</p>
                    <p className="mt-0.5 font-mono text-[11px] text-[#334155] tabular-nums">
                      {sc.heure_debut} – {sc.heure_fin}
                    </p>
                    <p className="mt-0.5 text-[11px] text-[#64748B]">
                      {sc.salle} · {sc.groupe}
                    </p>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="rounded-xl border border-[#E2E8F0] bg-white p-5 text-[12px] text-[#64748B]">
            <p className="font-semibold text-[#0F172A]">Format d&apos;import CSV/Excel</p>
            <p className="mt-1.5 leading-relaxed">
              Colonnes attendues :{' '}
              <span className="font-mono text-[#334155]">
                jour, heure_debut, heure_fin, matiere, type, enseignant, salle, groupe
              </span>
            </p>
          </div>
        </aside>
      </div>

      {/* Add / Edit / Move / Duplicate Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0F172A]/45 p-4">
          <div className="w-full max-w-lg rounded-xl border border-[#E2E8F0] bg-white p-6 shadow-xl">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-bold text-[#0F172A]">
                {editing ? 'Modifier / Déplacer la séance' : 'Ajouter une séance'}
              </h2>
              <button type="button" onClick={() => setModalOpen(false)} className="rounded-lg p-1 text-[#64748B] hover:bg-[#F1F5F9]">
                <X className="h-5 w-5" />
              </button>
            </div>
            <form onSubmit={handleSave} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-semibold text-[#475569]">Matière</label>
                <select required value={form.matiere_id} onChange={(e) => setForm({ ...form, matiere_id: e.target.value })} className="w-full rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm">
                  {meta?.matieres.map((m) => <option key={m.id} value={m.id}>{m.nom}</option>)}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#475569]">Type</label>
                <select required value={form.type_id} onChange={(e) => setForm({ ...form, type_id: e.target.value })} className="w-full rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm">
                  {meta?.typesSeance.map((t) => <option key={t.id} value={t.id}>{t.valeur === 'COUR' ? 'Cours' : t.valeur}</option>)}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#475569]">Jour</label>
                <select required value={form.jour} onChange={(e) => setForm({ ...form, jour: e.target.value })} className="w-full rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm">
                  {days.map((d) => <option key={d} value={d}>{d}</option>)}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#475569]">Heure début</label>
                <input type="time" required value={form.heure_debut} onChange={(e) => setForm({ ...form, heure_debut: e.target.value })} className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm font-mono" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#475569]">Heure fin</label>
                <input type="time" required value={form.heure_fin} onChange={(e) => setForm({ ...form, heure_fin: e.target.value })} className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm font-mono" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#475569]">Enseignant</label>
                <select required value={form.enseignant_id} onChange={(e) => setForm({ ...form, enseignant_id: e.target.value })} className="w-full rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm">
                  {meta?.enseignants.map((e) => <option key={e.id} value={e.id}>{e.nom}</option>)}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#475569]">Salle</label>
                <select required value={form.salle_id} onChange={(e) => setForm({ ...form, salle_id: e.target.value })} className="w-full rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm">
                  {meta?.salles.map((s) => <option key={s.id} value={s.id}>{s.nom}</option>)}
                </select>
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-semibold text-[#475569]">Groupe concerné</label>
                <select required value={form.liste_id} onChange={(e) => setForm({ ...form, liste_id: e.target.value })} className="w-full rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm">
                  {meta?.groupes.map((g) => <option key={g.id} value={g.id}>{g.nom} ({g.niveau} / {g.specialite})</option>)}
                </select>
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 sm:col-span-2">
                <div className="flex gap-2">
                  {editing && (
                    <>
                      <button type="button" onClick={() => handleDuplicate(editing)} className="flex items-center gap-1 rounded-lg border border-[#E2E8F0] px-3 py-2 text-xs font-semibold text-[#334155] hover:bg-[#F8FAFC]">
                        <Copy className="h-3.5 w-3.5" /> Dupliquer
                      </button>
                      <button type="button" onClick={() => handleDelete(editing.id)} className="flex items-center gap-1 rounded-lg border border-[#FCA5A5] bg-[#FEF2F2] px-3 py-2 text-xs font-semibold text-[#DC2626] hover:bg-[#FEE2E2]">
                        <Trash2 className="h-3.5 w-3.5" /> Supprimer
                      </button>
                    </>
                  )}
                </div>
                <div className="flex gap-2">
                  <button type="button" onClick={() => setModalOpen(false)} className="rounded-lg border border-[#E2E8F0] px-4 py-2 text-sm font-medium">
                    Annuler
                  </button>
                  <button type="submit" className="rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1D4ED8]">
                    Enregistrer
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
