import { useState, type FormEvent } from 'react';
import {
  BarChart3,
  CalendarDays,
  CheckCircle2,
  Contact2,
  Lock,
  Radio,
  ShieldCheck,
  User,
  Users,
  XCircle,
} from 'lucide-react';
import { apiFetch, type ComptePublic } from '../../commun/utils/api.ts';

interface LoginViewProps {
  portal: 'responsable' | 'admin';
  onSuccess: (compte: ComptePublic) => void;
  onSwitchPortal: (portal: 'responsable' | 'admin' | 'simulateur') => void;
}

export function LoginView({ portal, onSuccess, onSwitchPortal }: LoginViewProps) {
  const [username, setUsername] = useState(portal === 'responsable' ? 'demo' : 'admin');
  const [password, setPassword] = useState(portal === 'responsable' ? 'demo' : '');
  const [loading, setLoading] = useState(false);
  const [banner, setBanner] = useState<{ text: string; ok: boolean } | null>(null);
  const [shakeUser, setShakeUser] = useState(false);
  const [shakePass, setShakePass] = useState(false);

  const isAdmin = portal === 'admin';
  const espaceLabel = isAdmin ? 'Espace Administrateur' : 'Espace Responsable';
  const features = isAdmin
    ? [
        { icon: Users, text: 'Comptes étudiants, enseignants, responsables et agents' },
        { icon: Contact2, text: 'Badges RFID, salles et points de contrôle IoT' },
        { icon: BarChart3, text: 'Journal des accès et historique des actions' },
      ]
    : [
        { icon: Users, text: 'Étudiants, enseignants et listes' },
        { icon: CalendarDays, text: 'Emplois du temps, salles et matières' },
        { icon: BarChart3, text: 'Rapports et statistiques de présence' },
      ];

  const triggerShake = (which: 'user' | 'pass') => {
    if (which === 'user') {
      setShakeUser(true);
      setTimeout(() => setShakeUser(false), 320);
    } else {
      setShakePass(true);
      setTimeout(() => setShakePass(false), 320);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (loading) return;
    setBanner(null);

    if (!username.trim() || !password) {
      setBanner({ text: 'Veuillez remplir tous les champs', ok: false });
      triggerShake('user');
      return;
    }

    setLoading(true);
    try {
      const endpoint = isAdmin ? '/api/auth/admin/login' : '/api/auth/responsable/login';
      const data = await apiFetch<{ message: string; compte: ComptePublic }>(endpoint, {
        method: 'POST',
        body: JSON.stringify({ username: username.trim(), password }),
      });
      setBanner({ text: data.message, ok: true });
      setTimeout(() => onSuccess(data.compte), 500);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Erreur de connexion';
      setBanner({ text: message, ok: false });
      setPassword('');
      triggerShake('pass');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen w-full flex-col md:flex-row">
      {/* Left Brand Panel */}
      <div
        className="hidden flex-col justify-center px-12 py-12 text-white md:flex md:w-[46%] lg:w-[54%] lg:px-16"
        style={{ background: 'linear-gradient(135deg, #101830 0%, #2E2A7A 52%, #6366F1 100%)' }}
      >
        <div
          className="mb-6 flex h-16 w-16 items-center justify-center rounded-2xl shadow-lg"
          style={{ background: 'linear-gradient(135deg, #6366F1, #8B5CF6)' }}
        >
          <ShieldCheck className="h-8 w-8 text-white" />
        </div>
        <h1 className="max-w-lg text-3xl font-bold leading-tight lg:text-[34px]">
          Système de Gestion des Présences
        </h1>
        <p className="mt-3 text-base text-white/75">{espaceLabel}</p>

        <div className="mt-10 space-y-5">
          {features.map((f, idx) => {
            const Icon = f.icon;
            return (
              <div key={idx} className="flex items-center gap-4">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-white/15">
                  <Icon className="h-5 w-5 text-white" />
                </div>
                <span className="text-[15px] text-white/90">{f.text}</span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Right Login Card */}
      <div className="flex flex-1 flex-col items-center justify-center bg-[#F8FAFC] p-6 md:p-10">
        {/* Portal Switcher */}
        <div className="mb-6 flex flex-wrap items-center justify-center gap-2 rounded-xl border border-[#E2E8F0] bg-white p-1.5 shadow-sm">
          <button
            type="button"
            onClick={() => onSwitchPortal('responsable')}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
              portal === 'responsable'
                ? 'bg-[#6366F1] text-white'
                : 'text-[#64748B] hover:bg-[#F1F5F9]'
            }`}
          >
            Espace Responsable
          </button>
          <button
            type="button"
            onClick={() => onSwitchPortal('admin')}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
              portal === 'admin'
                ? 'bg-[#6366F1] text-white'
                : 'text-[#64748B] hover:bg-[#F1F5F9]'
            }`}
          >
            Espace Administrateur
          </button>
          <button
            type="button"
            onClick={() => onSwitchPortal('simulateur')}
            className="flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-xs font-semibold text-[#64748B] transition hover:bg-[#EEF2FF] hover:text-[#6366F1]"
          >
            <Radio className="h-3.5 w-3.5" />
            Simulateur RFID
          </button>
        </div>

        <form
          onSubmit={handleSubmit}
          className="w-full max-w-[420px] rounded-2xl border border-[#E2E8F0] bg-white p-8 shadow-lg shadow-slate-900/5"
        >
          <div className="mb-7 flex flex-col items-center text-center">
            <div
              className="mb-3 flex h-14 w-14 items-center justify-center rounded-2xl md:hidden"
              style={{ background: 'linear-gradient(135deg, #6366F1, #8B5CF6)' }}
            >
              <ShieldCheck className="h-7 w-7 text-white" />
            </div>
            <h2 className="text-[26px] font-bold text-[#1E293B]">Bienvenue</h2>
            <p className="mt-1 text-[13px] text-[#64748B]">
              Connectez-vous à votre compte ({espaceLabel})
            </p>
          </div>

          <div className="space-y-4">
            <div className={shakeUser ? 'animate-shake' : ''}>
              <label className="mb-1.5 block text-[13px] font-semibold text-[#1E293B]">
                Nom d&apos;utilisateur
              </label>
              <div className="relative">
                <User className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#64748B]" />
                <input
                  type="text"
                  autoFocus
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="Entrez votre nom d'utilisateur"
                  className="w-full rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] py-2.5 pl-10 pr-3 text-sm text-[#1E293B] outline-none transition focus:border-[#6366F1] focus:bg-white focus:ring-2 focus:ring-[#6366F1]/20"
                />
              </div>
            </div>

            <div className={shakePass ? 'animate-shake' : ''}>
              <label className="mb-1.5 block text-[13px] font-semibold text-[#1E293B]">
                Mot de passe
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#64748B]" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Entrez votre mot de passe"
                  className="w-full rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] py-2.5 pl-10 pr-3 text-sm text-[#1E293B] outline-none transition focus:border-[#6366F1] focus:bg-white focus:ring-2 focus:ring-[#6366F1]/20"
                />
              </div>
            </div>

            {banner && (
              <div
                className={`flex items-center gap-2 rounded-xl border px-3.5 py-2.5 text-[13px] font-medium ${
                  banner.ok
                    ? 'border-[#10B981]/40 bg-[#ECFDF5] text-[#065F46]'
                    : 'border-[#EF4444]/40 bg-[#FEF2F2] text-[#991B1B]'
                }`}
              >
                {banner.ok ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-[#10B981]" />
                ) : (
                  <XCircle className="h-4 w-4 shrink-0 text-[#EF4444]" />
                )}
                <span>{banner.text}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="mt-2 h-11 w-full rounded-xl text-sm font-semibold text-white shadow-md shadow-[#6366F1]/25 transition hover:opacity-95 disabled:opacity-60"
              style={{ background: 'linear-gradient(135deg, #6366F1, #8B5CF6)' }}
            >
              {loading ? 'Connexion...' : 'Se connecter'}
            </button>
          </div>

          <p className="mt-5 text-center text-[12px] text-[#64748B]">
            {isAdmin ? (
              <>
                Compte démo : <span className="font-mono font-semibold text-[#1E293B]">admin</span> /{' '}
                <span className="font-mono font-semibold text-[#1E293B]">admin1234</span>
              </>
            ) : (
              <>
                Compte démo : <span className="font-mono font-semibold text-[#1E293B]">demo</span> /{' '}
                <span className="font-mono font-semibold text-[#1E293B]">demo</span>
              </>
            )}
          </p>
        </form>
      </div>
    </div>
  );
}
