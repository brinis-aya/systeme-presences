import { useCallback, useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertTriangle,
  ArrowRight,
  Bell,
  Calendar,
  CalendarDays,
  Clock,
  DoorOpen,
  FileText,
  GraduationCap,
  RefreshCw,
  Users,
} from 'lucide-react';
import { apiFetch } from '../../commun/utils/api.ts';

interface DashboardPayload {
  dateFr: string;
  jour: string;
  heure: string;
  statistiques: {
    etudiants: number;
    enseignants: number;
    groupes: number;
    seances: number;
    tauxPresence: number | null;
    presents: number;
    retards: number;
    absents: number;
    totalPresences: number;
    notificationsNonTraitees: number;
    totalPv: number;
  };
  evolutionPresences: Array<{ date: string; fullDate: string; present: number; en_retard: number; absent: number; taux: number }>;
  repartitionStatuts: Array<{ name: string; value: number; color: string }>;
  comparaisonGroupes: Array<{ id: number; nom: string; effectif: number; present: number; en_retard: number; absent: number; taux: number }>;
  statsMatieres: Array<{ id: number; nom: string; seances: number; present: number; en_retard: number; absent: number; taux: number | null }>;
  occupationSalles: Array<{ id: number; nom: string; type: string; seances: number; heures: number; taux: number; occupeeMaintenant: boolean }>;
  seancesDuJour: Array<{ id: number; matiere: string; type: string; heure_debut: string; heure_fin: string; salle: string; enseignant: string; groupe: string }>;
  alertes: Array<{ id: number; type: string; horodatage: string; message: string; salle?: string }>;
}

const TYPE_STYLES: Record<string, string> = {
  COUR: 'bg-[#EFF6FF] text-[#1D4ED8] border-[#BFDBFE]',
  TD: 'bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]',
  TP: 'bg-[#ECFDF5] text-[#047857] border-[#A7F3D0]',
};

export function DashboardResponsable({ onNavigate }: { onNavigate: (key: string) => void }) {
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const res = await apiFetch<DashboardPayload>('/api/responsable/dashboard');
      setData(res);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur de chargement du tableau de bord');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    const t = setInterval(load, 60_000);
    return () => clearInterval(t);
  }, [load]);

  if (loading && !data) {
    return (
      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-[106px] animate-pulse rounded-xl border border-[#E2E8F0] bg-white" />
          ))}
        </div>
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="h-[300px] animate-pulse rounded-xl border border-[#E2E8F0] bg-white" />
          <div className="h-[300px] animate-pulse rounded-xl border border-[#E2E8F0] bg-white" />
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="rounded-xl border border-[#FCA5A5] bg-[#FEF2F2] p-6 text-sm text-[#991B1B]">
        {error ?? 'Données indisponibles'}
      </div>
    );
  }

  const s = data.statistiques;
  const totalP = s.presents + s.retards + s.absents || 1;
  const pctPresent = (s.presents / totalP) * 100;
  const pctRetard = (s.retards / totalP) * 100;
  const pctAbsent = (s.absents / totalP) * 100;

  return (
    <div className="mx-auto max-w-[1440px] space-y-6 pb-8">
      {/* Context Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[22px] font-bold tracking-tight text-[#0F172A]">
            Tableau de bord du département
          </h1>
          <p className="mt-0.5 flex flex-wrap items-center gap-2 text-[13px] text-[#64748B]">
            <span>Mathématiques et Informatique · FSEI Mostaganem</span>
            <span aria-hidden="true">·</span>
            <span className="capitalize">{data.dateFr}</span>
            <span aria-hidden="true">·</span>
            <span className="font-mono tabular-nums">{data.heure}</span>
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={load}
            className="flex h-9 items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-white px-3.5 text-[13px] font-medium text-[#334155] hover:bg-[#F8FAFC] whitespace-nowrap"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Actualiser
          </button>
          <button
            type="button"
            onClick={() => onNavigate('rapports')}
            className="flex h-9 items-center gap-1.5 rounded-lg bg-[#2563EB] px-4 text-[13px] font-semibold text-white hover:bg-[#1D4ED8] whitespace-nowrap"
          >
            Générer un rapport
          </button>
        </div>
      </div>

      {/* Primary KPI Row (4 main metrics) */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <button
          type="button"
          onClick={() => onNavigate('etudiants')}
          className="flex flex-col justify-between rounded-xl border border-[#E2E8F0] bg-white p-5 text-left transition hover:border-[#93C5FD]"
        >
          <div className="flex items-center justify-between text-[13px] font-medium text-[#64748B]">
            <span>Étudiants inscrits</span>
            <GraduationCap className="h-4 w-4 text-[#2563EB]" />
          </div>
          <p className="mt-3 text-[28px] font-bold leading-none text-[#0F172A] tabular-nums">{s.etudiants}</p>
          <p className="mt-2 text-[12px] text-[#64748B]">
            {s.groupes} groupe(s) · {s.enseignants} enseignant(s)
          </p>
        </button>

        <button
          type="button"
          onClick={() => onNavigate('rapports')}
          className="flex flex-col justify-between rounded-xl border border-[#E2E8F0] bg-white p-5 text-left transition hover:border-[#86EFAC]"
        >
          <div className="flex items-center justify-between text-[13px] font-medium text-[#64748B]">
            <span>Taux de présence global</span>
            <Users className="h-4 w-4 text-[#16A34A]" />
          </div>
          <p className="mt-3 text-[28px] font-bold leading-none text-[#0F172A] tabular-nums">
            {s.tauxPresence !== null ? `${s.tauxPresence}%` : '—'}
          </p>
          <p className="mt-2 text-[12px] text-[#64748B]">
            {s.presents} présent(s) · {s.retards} retard(s) · {s.absents} absent(s)
          </p>
        </button>

        <button
          type="button"
          onClick={() => onNavigate('emplois_du_temps')}
          className="flex flex-col justify-between rounded-xl border border-[#E2E8F0] bg-white p-5 text-left transition hover:border-[#93C5FD]"
        >
          <div className="flex items-center justify-between text-[13px] font-medium text-[#64748B]">
            <span>Séances programmées</span>
            <CalendarDays className="h-4 w-4 text-[#2563EB]" />
          </div>
          <p className="mt-3 text-[28px] font-bold leading-none text-[#0F172A] tabular-nums">{s.seances}</p>
          <p className="mt-2 text-[12px] text-[#64748B]">
            {data.seancesDuJour.length} séance(s) aujourd&apos;hui ({data.jour})
          </p>
        </button>

        <button
          type="button"
          onClick={() => onNavigate('notifications')}
          className="flex flex-col justify-between rounded-xl border border-[#E2E8F0] bg-white p-5 text-left transition hover:border-[#FCA5A5]"
        >
          <div className="flex items-center justify-between text-[13px] font-medium text-[#64748B]">
            <span>Alertes &amp; Procès-verbaux</span>
            <Bell className="h-4 w-4 text-[#DC2626]" />
          </div>
          <p className="mt-3 text-[28px] font-bold leading-none text-[#0F172A] tabular-nums">
            {s.notificationsNonTraitees}
          </p>
          <p className="mt-2 text-[12px] text-[#64748B]">
            notification(s) non traitée(s) · {s.totalPv} PV généré(s)
          </p>
        </button>
      </div>

      {/* Attendance Summary Bar + Donut (Aspire Academy inspired) */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="flex flex-col justify-between rounded-xl border border-[#E2E8F0] bg-white p-6 lg:col-span-7">
          <div>
            <div className="flex items-center justify-between">
              <h2 className="text-[16px] font-bold text-[#0F172A]">Synthèse des présences</h2>
              <button
                type="button"
                onClick={() => onNavigate('rapports')}
                className="flex items-center gap-1 text-[12.5px] font-semibold text-[#2563EB] hover:underline whitespace-nowrap"
              >
                Détail complet <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
            <div className="mt-4 flex items-baseline gap-2">
              <span className="text-[32px] font-bold text-[#0F172A] tabular-nums">
                {s.presents + s.retards}
              </span>
              <span className="text-[15px] text-[#64748B] tabular-nums">/ {s.totalPresences} enregistrements</span>
            </div>

            {/* Segmented Bar */}
            <div className="mt-4 flex h-6 w-full gap-1 overflow-hidden rounded-lg bg-[#F1F5F9]">
              {s.presents > 0 && (
                <div
                  className="h-full bg-[#2563EB] transition-all"
                  style={{ width: `${pctPresent}%` }}
                  title={`Présents : ${s.presents}`}
                />
              )}
              {s.retards > 0 && (
                <div
                  className="h-full bg-[#F59E0B] transition-all"
                  style={{ width: `${pctRetard}%` }}
                  title={`En retard : ${s.retards}`}
                />
              )}
              {s.absents > 0 && (
                <div
                  className="h-full bg-[#EF4444] transition-all"
                  style={{ width: `${pctAbsent}%` }}
                  title={`Absents : ${s.absents}`}
                />
              )}
            </div>

            <div className="mt-5 grid grid-cols-3 gap-4 border-t border-[#F1F5F9] pt-4">
              <div>
                <p className="text-[12px] text-[#64748B]">Présents</p>
                <p className="mt-1 text-[20px] font-bold text-[#2563EB] tabular-nums">{s.presents}</p>
              </div>
              <div>
                <p className="text-[12px] text-[#64748B]">En retard</p>
                <p className="mt-1 text-[20px] font-bold text-[#D97706] tabular-nums">{s.retards}</p>
              </div>
              <div>
                <p className="text-[12px] text-[#64748B]">Absents</p>
                <p className="mt-1 text-[20px] font-bold text-[#DC2626] tabular-nums">{s.absents}</p>
              </div>
            </div>
          </div>

          <div className="mt-5 flex flex-wrap gap-6 border-t border-[#F1F5F9] pt-4 text-[12.5px] text-[#475569]">
            <span><strong className="text-[#0F172A] tabular-nums">{s.enseignants}</strong> enseignants</span>
            <span><strong className="text-[#0F172A] tabular-nums">{s.groupes}</strong> groupes</span>
            <span><strong className="text-[#0F172A] tabular-nums">{s.seances}</strong> séances/sem.</span>
            <span><strong className="text-[#0F172A] tabular-nums">{s.totalPv}</strong> PV émis</span>
          </div>
        </div>

        <div className="rounded-xl border border-[#E2E8F0] bg-white p-6 lg:col-span-5">
          <h2 className="text-[16px] font-bold text-[#0F172A]">Répartition des statuts</h2>
          <div className="mt-2 flex h-[220px] items-center justify-center gap-6">
            <div className="h-[190px] w-[190px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.repartitionStatuts}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={56}
                    outerRadius={82}
                    paddingAngle={3}
                  >
                    {data.repartitionStatuts.map((entry, idx) => (
                      <Cell key={idx} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-3 text-[13px]">
              {data.repartitionStatuts.map((st) => {
                const pct = s.totalPresences > 0 ? Math.round((st.value * 100) / s.totalPresences) : 0;
                return (
                  <div key={st.name} className="flex items-center gap-2.5">
                    <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: st.color }} />
                    <span className="w-20 text-[#475569]">{st.name}</span>
                    <span className="font-bold text-[#0F172A] tabular-nums">{st.value}</span>
                    <span className="text-xs text-[#64748B] tabular-nums">({pct}%)</span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Evolution & Group Comparison */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-6 lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-[16px] font-bold text-[#0F172A]">Évolution du taux de présence</h2>
            <span className="text-[12px] text-[#64748B]">Par date de séance</span>
          </div>
          <div className="h-[240px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.evolutionPresences}>
                <defs>
                  <linearGradient id="areaBlue" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#2563EB" stopOpacity={0.22} />
                    <stop offset="95%" stopColor="#2563EB" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="date" tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} unit="%" />
                <Tooltip formatter={(v: unknown) => [`${v ?? 0}%`, 'Taux de présence']} />
                <Area type="monotone" dataKey="taux" stroke="#2563EB" strokeWidth={2.5} fill="url(#areaBlue)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-[#E2E8F0] bg-white p-6 lg:col-span-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-[16px] font-bold text-[#0F172A]">Comparaison des groupes</h2>
            <button
              type="button"
              onClick={() => onNavigate('groupes')}
              className="text-[12px] font-semibold text-[#2563EB] hover:underline"
            >
              Gérer
            </button>
          </div>
          <div className="h-[240px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.comparaisonGroupes} barSize={28}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="nom" tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                <Tooltip />
                <Bar dataKey="present" name="Présent" stackId="a" fill="#2563EB" radius={[0, 0, 0, 0]} />
                <Bar dataKey="en_retard" name="En retard" stackId="a" fill="#F59E0B" />
                <Bar dataKey="absent" name="Absent" stackId="a" fill="#EF4444" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Today's Sessions + Alerts */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-6 lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Calendar className="h-4 w-4 text-[#2563EB]" />
              <h2 className="text-[16px] font-bold text-[#0F172A]">
                Séances du jour ({data.jour})
              </h2>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('emplois_du_temps')}
              className="text-[12.5px] font-semibold text-[#2563EB] hover:underline"
            >
              Voir l&apos;emploi du temps
            </button>
          </div>

          {data.seancesDuJour.length === 0 ? (
            <p className="py-10 text-center text-sm text-[#64748B]">
              Aucune séance programmée pour aujourd&apos;hui ({data.jour}).
            </p>
          ) : (
            <div className="divide-y divide-[#F1F5F9]">
              {data.seancesDuJour.map((sc) => (
                <div key={sc.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-[#0F172A]">{sc.matiere}</span>
                      <span
                        className={`rounded border px-1.5 py-0.5 text-[11px] font-semibold ${
                          TYPE_STYLES[sc.type] ?? 'bg-slate-100 text-slate-700 border-slate-200'
                        }`}
                      >
                        {sc.type === 'COUR' ? 'Cours' : sc.type}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[12.5px] text-[#64748B]">
                      {sc.enseignant} · {sc.groupe} · Salle {sc.salle}
                    </p>
                  </div>
                  <div className="flex items-center gap-1.5 font-mono text-[12.5px] font-medium text-[#334155] tabular-nums">
                    <Clock className="h-3.5 w-3.5 text-[#64748B]" />
                    {sc.heure_debut} – {sc.heure_fin}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-[#E2E8F0] bg-white p-6 lg:col-span-5">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-[#D97706]" />
              <h2 className="text-[16px] font-bold text-[#0F172A]">Alertes importantes</h2>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('notifications')}
              className="text-[12.5px] font-semibold text-[#2563EB] hover:underline"
            >
              Tout voir
            </button>
          </div>
          {data.alertes.length === 0 ? (
            <p className="py-10 text-center text-sm text-[#64748B]">
              Aucune alerte non traitée.
            </p>
          ) : (
            <div className="divide-y divide-[#F1F5F9]">
              {data.alertes.map((a) => (
                <div key={a.id} className="py-3">
                  <div className="flex items-center justify-between text-[12px]">
                    <span
                      className={`font-semibold ${
                        a.type === 'enseignant_absent' ? 'text-[#DC2626]' : 'text-[#D97706]'
                      }`}
                    >
                      {a.type === 'enseignant_absent' ? 'Enseignant absent' : 'Salle sans étudiant'}
                    </span>
                    <span className="font-mono text-[#64748B] tabular-nums">
                      {a.horodatage.slice(0, 16)}
                    </span>
                  </div>
                  <p className="mt-1 text-[13px] text-[#334155]">{a.message}</p>
                </div>
              ))}
            </div>
          )}

          <div className="mt-4 flex items-center justify-between border-t border-[#F1F5F9] pt-4">
            <button
              type="button"
              onClick={() => onNavigate('pv')}
              className="flex items-center gap-1.5 text-[12.5px] font-semibold text-[#0F172A] hover:text-[#2563EB]"
            >
              <FileText className="h-4 w-4" />
              Consulter les PV ({s.totalPv})
            </button>
            <button
              type="button"
              onClick={() => onNavigate('salles')}
              className="flex items-center gap-1.5 text-[12.5px] font-semibold text-[#0F172A] hover:text-[#2563EB]"
            >
              <DoorOpen className="h-4 w-4" />
              Occupation des salles
            </button>
          </div>
        </div>
      </div>

      {/* Subject stats & Room Occupancy */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-6">
          <h2 className="mb-4 text-[16px] font-bold text-[#0F172A]">Statistiques par matière</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-[#E2E8F0] text-[12px] font-semibold text-[#64748B]">
                <tr>
                  <th className="py-2 pr-3">Matière</th>
                  <th className="py-2 pr-3 text-right">Séances</th>
                  <th className="py-2 pr-3 text-right">Prés.</th>
                  <th className="py-2 pr-3 text-right">Ret.</th>
                  <th className="py-2 pr-3 text-right">Abs.</th>
                  <th className="py-2 text-right">Taux</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F1F5F9]">
                {data.statsMatieres.map((m) => (
                  <tr key={m.id}>
                    <td className="py-2.5 pr-3 font-medium text-[#0F172A]">{m.nom}</td>
                    <td className="py-2.5 pr-3 text-right tabular-nums text-[#64748B]">{m.seances}</td>
                    <td className="py-2.5 pr-3 text-right tabular-nums text-[#16A34A]">{m.present}</td>
                    <td className="py-2.5 pr-3 text-right tabular-nums text-[#D97706]">{m.en_retard}</td>
                    <td className="py-2.5 pr-3 text-right tabular-nums text-[#DC2626]">{m.absent}</td>
                    <td className="py-2.5 text-right font-semibold tabular-nums text-[#0F172A]">
                      {m.taux !== null ? `${m.taux}%` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-xl border border-[#E2E8F0] bg-white p-6">
          <h2 className="mb-4 text-[16px] font-bold text-[#0F172A]">Occupation des salles</h2>
          <div className="space-y-4">
            {data.occupationSalles.map((sl) => (
              <div key={sl.id}>
                <div className="mb-1.5 flex items-center justify-between text-[13px]">
                  <span className="font-medium text-[#0F172A]">
                    {sl.nom}{' '}
                    <span className="text-[12px] font-normal text-[#64748B]">
                      · {sl.type} · {sl.heures}h/sem.
                    </span>
                  </span>
                  <span className="font-semibold tabular-nums text-[#0F172A]">
                    {sl.taux}% ·{' '}
                    <span className={sl.occupeeMaintenant ? 'text-[#D97706]' : 'text-[#16A34A]'}>
                      {sl.occupeeMaintenant ? 'Occupée' : 'Libre'}
                    </span>
                  </span>
                </div>
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#F1F5F9]">
                  <div
                    className="h-full rounded-full bg-[#2563EB] transition-all"
                    style={{ width: `${sl.taux}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
