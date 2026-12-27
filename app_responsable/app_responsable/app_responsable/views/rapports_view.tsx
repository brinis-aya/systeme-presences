import { useCallback, useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Download, FileSpreadsheet, Filter } from 'lucide-react';
import { apiFetch } from '../../commun/utils/api.ts';
import { exportExcel, exportOfficialPdf } from '../../commun/utils/export.ts';

interface ReportMeta {
  groupes: Array<{ id: number; nom: string }>;
  matieres: Array<{ id: number; nom: string }>;
  enseignants: Array<{ id: number; nom: string }>;
  salles: Array<{ id: number; nom: string }>;
  etudiants: Array<{ id: number; matricule: string; nom: string; prenom: string }>;
}

interface ReportResponse {
  type: string;
  titre: string;
  periode: string;
  dateGeneration: string;
  synthese: {
    seances: number;
    presents: number;
    retards: number;
    absents: number;
    tauxPresence: number;
    tauxRetard: number;
    tauxAbsence: number;
    tauxOccupationSalles: number;
  };
  columns: string[];
  rows: Array<Record<string, string | number>>;
  chartData: Array<{ label: string; present: number; en_retard: number; absent: number; taux: number }>;
}

const REPORT_TYPES = [
  { key: 'general', label: '1. Rapport général du département' },
  { key: 'groupe', label: '2. Présence par groupe' },
  { key: 'matiere', label: '3. Présence par matière' },
  { key: 'etudiant', label: '4. Rapport individuel étudiant' },
  { key: 'enseignant', label: '5. Rapport par enseignant' },
  { key: 'salle', label: '6. Occupation des salles' },
  { key: 'particulieres', label: '7. Séances particulières' },
  { key: 'pv', label: '8. Absences collectives (PV)' },
];

export function RapportsView() {
  const [meta, setMeta] = useState<ReportMeta | null>(null);
  const [reportType, setReportType] = useState('general');
  const [du, setDu] = useState('');
  const [au, setAu] = useState('');
  const [groupeId, setGroupeId] = useState('');
  const [matiereId, setMatiereId] = useState('');
  const [ensId, setEnsId] = useState('');
  const [salleId, setSalleId] = useState('');
  const [etuId, setEtuId] = useState('');
  const [data, setData] = useState<ReportResponse | null>(null);

  useEffect(() => {
    apiFetch<ReportMeta>('/api/responsable/meta').then(setMeta).catch(() => {});
  }, []);

  const load = useCallback(async () => {
    const p = new URLSearchParams({ type: reportType });
    if (du) p.set('du', du);
    if (au) p.set('au', au);
    if (groupeId) p.set('groupe_id', groupeId);
    if (matiereId) p.set('matiere_id', matiereId);
    if (ensId) p.set('enseignant_id', ensId);
    if (salleId) p.set('salle_id', salleId);
    if (etuId) p.set('etudiant_id', etuId);
    const res = await apiFetch<ReportResponse>(`/api/responsable/rapports?${p.toString()}`);
    setData(res);
  }, [reportType, du, au, groupeId, matiereId, ensId, salleId, etuId]);

  useEffect(() => {
    load();
  }, [load]);

  const handlePdf = () => {
    if (!data) return;
    exportOfficialPdf({
      titre: data.titre,
      periode: data.periode,
      resume: [
        { label: 'Séances', value: String(data.synthese.seances) },
        { label: 'Taux de présence', value: `${data.synthese.tauxPresence}%` },
        { label: 'Taux de retard', value: `${data.synthese.tauxRetard}%` },
        { label: "Taux d'absence", value: `${data.synthese.tauxAbsence}%` },
      ],
      columns: data.columns,
      rows: data.rows.map((r) => data.columns.map((c) => r[c] ?? '—')),
      filename: `rapport_${data.type}_fsei_mostaganem.pdf`,
    });
  };

  const handleExcel = () => {
    if (!data) return;
    exportExcel(data.type, data.rows, `rapport_${data.type}_fsei_mostaganem.xlsx`);
  };

  const resetFilters = () => {
    setDu(''); setAu(''); setGroupeId(''); setMatiereId(''); setEnsId(''); setSalleId(''); setEtuId('');
  };

  return (
    <div className="mx-auto max-w-[1440px] space-y-5 pb-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[22px] font-bold text-[#0F172A]">Rapports et statistiques</h1>
          <p className="text-[13px] text-[#64748B]">
            Université Abdelhamid Ibn Badis Mostaganem · FSEI · Exports PDF et Excel officiels
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleExcel}
            className="flex h-9 items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3.5 text-[13px] font-medium text-[#334155] hover:bg-[#F8FAFC] whitespace-nowrap"
          >
            <FileSpreadsheet className="h-4 w-4 text-[#16A34A]" /> Exporter Excel
          </button>
          <button
            type="button"
            onClick={handlePdf}
            className="flex h-9 items-center gap-1.5 rounded-lg bg-[#2563EB] px-4 text-[13px] font-semibold text-white hover:bg-[#1D4ED8] whitespace-nowrap"
          >
            <Download className="h-4 w-4" /> Exporter PDF officiel
          </button>
        </div>
      </div>

      {/* Report Type Selector */}
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {REPORT_TYPES.map((rt) => (
          <button
            key={rt.key}
            type="button"
            onClick={() => setReportType(rt.key)}
            className={`rounded-lg border px-3.5 py-2.5 text-left text-[12.5px] font-semibold transition ${
              reportType === rt.key
                ? 'border-[#2563EB] bg-[#EFF6FF] text-[#1D4ED8]'
                : 'border-[#E2E8F0] bg-white text-[#334155] hover:bg-[#F8FAFC]'
            }`}
          >
            {rt.label}
          </button>
        ))}
      </div>

      {/* Filters */}
      <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
        <div className="mb-3 flex items-center justify-between">
          <span className="flex items-center gap-1.5 text-[13px] font-semibold text-[#0F172A]">
            <Filter className="h-3.5 w-3.5 text-[#64748B]" /> Filtres du rapport
          </span>
          <button type="button" onClick={resetFilters} className="text-xs font-medium text-[#2563EB] hover:underline">
            Réinitialiser
          </button>
        </div>
        <div className="grid grid-cols-2 gap-2.5 md:grid-cols-4 lg:grid-cols-7">
          <input type="date" value={du} onChange={(e) => setDu(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1.5 text-[12.5px]" title="Date de début" />
          <input type="date" value={au} onChange={(e) => setAu(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1.5 text-[12.5px]" title="Date de fin" />
          <select value={groupeId} onChange={(e) => setGroupeId(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1.5 text-[12.5px]">
            <option value="">Groupe : Tous</option>
            {meta?.groupes.map((g) => <option key={g.id} value={g.id}>{g.nom}</option>)}
          </select>
          <select value={matiereId} onChange={(e) => setMatiereId(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1.5 text-[12.5px]">
            <option value="">Matière : Toutes</option>
            {meta?.matieres.map((m) => <option key={m.id} value={m.id}>{m.nom}</option>)}
          </select>
          <select value={ensId} onChange={(e) => setEnsId(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1.5 text-[12.5px]">
            <option value="">Enseignant : Tous</option>
            {meta?.enseignants.map((e) => <option key={e.id} value={e.id}>{e.nom}</option>)}
          </select>
          <select value={salleId} onChange={(e) => setSalleId(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1.5 text-[12.5px]">
            <option value="">Salle : Toutes</option>
            {meta?.salles.map((s) => <option key={s.id} value={s.id}>{s.nom}</option>)}
          </select>
          <select value={etuId} onChange={(e) => setEtuId(e.target.value)} className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1.5 text-[12.5px]">
            <option value="">Étudiant : Tous</option>
            {meta?.etudiants.map((e) => <option key={e.id} value={e.id}>{e.matricule} – {e.prenom} {e.nom}</option>)}
          </select>
        </div>
      </div>

      {data && (
        <>
          {/* Summary KPI Strip */}
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-8">
            {[
              { label: 'Séances', val: data.synthese.seances, color: 'text-[#0F172A]' },
              { label: 'Présences', val: data.synthese.presents, color: 'text-[#16A34A]' },
              { label: 'Retards', val: data.synthese.retards, color: 'text-[#D97706]' },
              { label: 'Absences', val: data.synthese.absents, color: 'text-[#DC2626]' },
              { label: 'Taux prés.', val: `${data.synthese.tauxPresence}%`, color: 'text-[#2563EB]' },
              { label: 'Taux retard', val: `${data.synthese.tauxRetard}%`, color: 'text-[#D97706]' },
              { label: 'Taux abs.', val: `${data.synthese.tauxAbsence}%`, color: 'text-[#DC2626]' },
              { label: 'Occup. salles', val: `${data.synthese.tauxOccupationSalles}%`, color: 'text-[#0F172A]' },
            ].map((k) => (
              <div key={k.label} className="rounded-xl border border-[#E2E8F0] bg-white p-3.5">
                <p className="text-[11px] font-medium text-[#64748B]">{k.label}</p>
                <p className={`mt-1 text-[20px] font-bold tabular-nums ${k.color}`}>{k.val}</p>
              </div>
            ))}
          </div>

          {/* Chart */}
          {data.chartData.length > 0 && (
            <div className="rounded-xl border border-[#E2E8F0] bg-white p-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-[15px] font-bold text-[#0F172A]">{data.titre}</h2>
                <span className="text-[12px] text-[#64748B]">
                  {data.periode} · Généré le {data.dateGeneration}
                </span>
              </div>
              <div className="h-[250px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.chartData} barSize={28}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                    <XAxis dataKey="label" tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                    <Tooltip />
                    <Bar dataKey="present" name="Présent" fill="#2563EB" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="en_retard" name="En retard" fill="#F59E0B" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="absent" name="Absent" fill="#EF4444" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* Detailed Table */}
          <div className="overflow-x-auto rounded-xl border border-[#E2E8F0] bg-white">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-[12px] font-semibold text-[#64748B]">
                <tr>
                  {data.columns.map((c) => (
                    <th key={c} className="px-4 py-3 whitespace-nowrap">{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F1F5F9]">
                {data.rows.length === 0 ? (
                  <tr>
                    <td colSpan={data.columns.length} className="px-4 py-10 text-center text-[#64748B]">
                      Aucune donnée pour les filtres sélectionnés.
                    </td>
                  </tr>
                ) : (
                  data.rows.map((row, idx) => (
                    <tr key={idx} className="hover:bg-[#F8FAFC]">
                      {data.columns.map((c) => (
                        <td key={c} className="px-4 py-2.5 tabular-nums whitespace-nowrap">
                          {row[c] ?? '—'}
                        </td>
                      ))}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
