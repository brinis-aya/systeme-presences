import { useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  KeyRound,
  Save,
  ShieldCheck,
  Sliders,
  User,
} from 'lucide-react';
import { apiFetch, type ComptePublic } from '../../commun/utils/api.ts';

// ---------- PARAMETRES DES SEUILS ----------
interface ParametresSeuils {
  seuil_retard: number;
  delai_enseignant_absent: number;
  delai_salle_vide: number;
  delai_sortie_non_badgee: number;
  delai_entree_enseignant: number;
  updated_at?: string;
  updated_by?: string;
}

export function ParametresSeuilsView() {
  const [form, setForm] = useState<ParametresSeuils>({
    seuil_retard: 15,
    delai_enseignant_absent: 30,
    delai_salle_vide: 20,
    delai_sortie_non_badgee: 10,
    delai_entree_enseignant: 15,
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  useEffect(() => {
    setLoading(true);
    apiFetch<ParametresSeuils>('/api/responsable/parametres')
      .then(setForm)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const ruleInvalid = form.delai_salle_vide < form.seuil_retard;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (ruleInvalid) {
      setFeedback({
        type: 'err',
        text: "Le délai de salle sans étudiant doit être supérieur ou égal au seuil de retard.",
      });
      return;
    }
    setSaving(true);
    setFeedback(null);
    try {
      const res = await apiFetch<{ message: string; parametres: ParametresSeuils }>(
        '/api/responsable/parametres',
        { method: 'PUT', body: JSON.stringify(form) },
      );
      setForm(res.parametres);
      setFeedback({ type: 'ok', text: res.message });
    } catch (err) {
      setFeedback({
        type: 'err',
        text: err instanceof Error ? err.message : "Erreur lors de l'enregistrement.",
      });
    } finally {
      setSaving(false);
    }
  };

  const fields: Array<{
    key: keyof ParametresSeuils;
    label: string;
    desc: string;
  }> = [
    {
      key: 'seuil_retard',
      label: 'Seuil de retard étudiant (min)',
      desc: "Au-delà de ce délai après le début de séance, le badgage est classé « En retard ».",
    },
    {
      key: 'delai_enseignant_absent',
      label: "Délai d'absence enseignant (min)",
      desc: "Si l'enseignant n'a pas badgé passé ce délai, une alerte est envoyée au Responsable.",
    },
    {
      key: 'delai_salle_vide',
      label: 'Délai salle vide / PV absence collective (min)',
      desc: "Doit être ≥ seuil de retard. Déclenche un PV uniquement si l'enseignant est présent.",
    },
    {
      key: 'delai_sortie_non_badgee',
      label: 'Délai de sortie non badgée (min)',
      desc: 'Tolérance accordée avant clôture automatique après la fin du créneau.',
    },
    {
      key: 'delai_entree_enseignant',
      label: "Délai d'entrée anticipée enseignant (min)",
      desc: "Fenêtre d'ouverture autorisée avant l'heure officielle de début de la séance.",
    },
  ];

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div>
        <h1 className="text-xl font-bold text-[#0F172A]">Paramètres des seuils temporels</h1>
        <p className="text-sm text-[#64748B]">
          Ces paramètres gouvernent le contrôle d&apos;accès en temps réel et sont immédiatement appliqués au simulateur RFID.
        </p>
      </div>

      {feedback && (
        <div
          className={`flex items-center gap-2 rounded-xl border px-4 py-3 text-sm font-medium ${
            feedback.type === 'ok'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border-rose-200 bg-rose-50 text-rose-800'
          }`}
        >
          {feedback.type === 'ok' ? (
            <CheckCircle2 className="h-4 w-4 shrink-0" />
          ) : (
            <AlertCircle className="h-4 w-4 shrink-0" />
          )}
          {feedback.text}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-10 text-center text-sm text-[#64748B]">
          Chargement des paramètres...
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4 rounded-xl border border-[#E2E8F0] bg-white p-6">
          <div className="flex items-center gap-2 border-b border-[#E2E8F0] pb-3">
            <Sliders className="h-4 w-4 text-[#2563EB]" />
            <h2 className="text-sm font-bold text-[#0F172A]">Règles de détection automatique</h2>
          </div>

          <div className="space-y-4">
            {fields.map((f) => (
              <div
                key={f.key}
                className="flex flex-col justify-between gap-3 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-4 sm:flex-row sm:items-center"
              >
                <div className="min-w-0">
                  <label className="block text-sm font-semibold text-[#0F172A]">{f.label}</label>
                  <p className="mt-0.5 text-xs text-[#64748B]">{f.desc}</p>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <input
                    type="number"
                    min={1}
                    max={120}
                    value={Number(form[f.key] ?? 0)}
                    onChange={(e) =>
                      setForm((prev) => ({ ...prev, [f.key]: Number(e.target.value) }))
                    }
                    className="w-24 rounded-lg border border-[#CBD5E1] bg-white px-3 py-2 text-right font-mono text-sm font-semibold text-[#0F172A] outline-none focus:border-[#2563EB]"
                  />
                  <span className="w-7 text-xs font-medium text-[#64748B]">min</span>
                </div>
              </div>
            ))}
          </div>

          {ruleInvalid && (
            <div className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-800">
              <AlertCircle className="h-4 w-4 shrink-0" />
              Contrainte SyRS non respectée : le délai de salle vide ({form.delai_salle_vide} min) doit être supérieur ou égal au seuil de retard ({form.seuil_retard} min).
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E2E8F0] pt-4">
            <p className="text-xs text-[#64748B]">
              {form.updated_at
                ? `Dernière modification : ${form.updated_at}${form.updated_by ? ` par ${form.updated_by}` : ''}`
                : 'Valeurs par défaut du département.'}
            </p>
            <button
              type="submit"
              disabled={saving || ruleInvalid}
              className="flex items-center gap-1.5 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1D4ED8] disabled:opacity-45"
            >
              <Save className="h-4 w-4" />
              {saving ? 'Enregistrement...' : 'Enregistrer les seuils'}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

// ---------- PROFIL RESPONSABLE ----------
interface ProfileData {
  id: number;
  username: string;
  nom: string;
  prenom: string;
  email: string;
  telephone: string;
  role: string;
  departement: string;
  faculte: string;
  universite: string;
}

export function ProfilResponsableView({
  onProfileUpdated,
}: {
  onProfileUpdated?: (compte: ComptePublic) => void;
}) {
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [nom, setNom] = useState('');
  const [prenom, setPrenom] = useState('');
  const [email, setEmail] = useState('');
  const [telephone, setTelephone] = useState('');
  const [savingInfo, setSavingInfo] = useState(false);
  const [infoMsg, setInfoMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [savingPwd, setSavingPwd] = useState(false);
  const [pwdMsg, setPwdMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  useEffect(() => {
    apiFetch<ProfileData>('/api/responsable/profile')
      .then((p) => {
        setProfile(p);
        setNom(p.nom);
        setPrenom(p.prenom);
        setEmail(p.email);
        setTelephone(p.telephone);
      })
      .catch(() => {});
  }, []);

  const handleSaveInfo = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingInfo(true);
    setInfoMsg(null);
    try {
      const res = await apiFetch<{ message: string; compte: ComptePublic }>(
        '/api/responsable/profile',
        { method: 'PUT', body: JSON.stringify({ nom, prenom, email, telephone }) },
      );
      setInfoMsg({ type: 'ok', text: res.message });
      onProfileUpdated?.(res.compte);
    } catch (err) {
      setInfoMsg({ type: 'err', text: err instanceof Error ? err.message : 'Erreur de mise à jour.' });
    } finally {
      setSavingInfo(false);
    }
  };

  const handleSavePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newPassword !== confirmPassword) {
      setPwdMsg({ type: 'err', text: 'La confirmation du mot de passe ne correspond pas.' });
      return;
    }
    setSavingPwd(true);
    setPwdMsg(null);
    try {
      const res = await apiFetch<{ message: string }>('/api/responsable/profile/password', {
        method: 'PUT',
        body: JSON.stringify({ currentPassword, newPassword }),
      });
      setPwdMsg({ type: 'ok', text: res.message });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      setPwdMsg({ type: 'err', text: err instanceof Error ? err.message : 'Erreur de sécurité.' });
    } finally {
      setSavingPwd(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div>
        <h1 className="text-xl font-bold text-[#0F172A]">Mon profil</h1>
        <p className="text-sm text-[#64748B]">
          Consultez et mettez à jour vos informations personnelles et vos identifiants de connexion.
        </p>
      </div>

      {/* Identity banner */}
      <div className="flex flex-wrap items-center gap-4 rounded-xl border border-[#E2E8F0] bg-white p-5">
        <div className="flex h-14 w-14 items-center justify-center rounded-full bg-[#0F1B35] text-xl font-bold text-white">
          {(prenom.trim().charAt(0) || profile?.username.charAt(0) || 'R').toUpperCase()}
        </div>
        <div className="min-w-0 flex-1">
          <h2 className="text-lg font-bold text-[#0F172A]">
            {prenom} {nom}
          </h2>
          <p className="text-xs font-medium text-[#2563EB]">{profile?.role ?? 'Responsable du département'}</p>
          <p className="mt-0.5 text-xs text-[#64748B]">
            {profile?.departement} · {profile?.faculte} · {profile?.universite}
          </p>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        {/* Personal Info Form */}
        <form onSubmit={handleSaveInfo} className="space-y-4 rounded-xl border border-[#E2E8F0] bg-white p-6">
          <div className="flex items-center gap-2 border-b border-[#E2E8F0] pb-3">
            <User className="h-4 w-4 text-[#2563EB]" />
            <h3 className="text-sm font-bold text-[#0F172A]">Informations personnelles</h3>
          </div>
          {infoMsg && (
            <div
              className={`rounded-lg border px-3 py-2 text-xs font-medium ${
                infoMsg.type === 'ok'
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                  : 'border-rose-200 bg-rose-50 text-rose-800'
              }`}
            >
              {infoMsg.text}
            </div>
          )}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-[#334155]">Prénom</label>
              <input
                type="text"
                value={prenom}
                onChange={(e) => setPrenom(e.target.value)}
                required
                className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-[#334155]">Nom</label>
              <input
                type="text"
                value={nom}
                onChange={(e) => setNom(e.target.value)}
                required
                className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
              />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#334155]">Email universitaire</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#334155]">Téléphone</label>
            <input
              type="tel"
              value={telephone}
              onChange={(e) => setTelephone(e.target.value)}
              placeholder="+213 ..."
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
            />
          </div>
          <button
            type="submit"
            disabled={savingInfo}
            className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-[#2563EB] py-2 text-sm font-semibold text-white hover:bg-[#1D4ED8] disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            {savingInfo ? 'Enregistrement...' : 'Mettre à jour le profil'}
          </button>
        </form>

        {/* Password Form */}
        <form onSubmit={handleSavePassword} className="space-y-4 rounded-xl border border-[#E2E8F0] bg-white p-6">
          <div className="flex items-center gap-2 border-b border-[#E2E8F0] pb-3">
            <KeyRound className="h-4 w-4 text-[#2563EB]" />
            <h3 className="text-sm font-bold text-[#0F172A]">Sécurité du compte</h3>
          </div>
          {pwdMsg && (
            <div
              className={`rounded-lg border px-3 py-2 text-xs font-medium ${
                pwdMsg.type === 'ok'
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                  : 'border-rose-200 bg-rose-50 text-rose-800'
              }`}
            >
              {pwdMsg.text}
            </div>
          )}
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#334155]">Mot de passe actuel</label>
            <input
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#334155]">Nouveau mot de passe</label>
            <input
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              minLength={6}
              required
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#334155]">Confirmer le nouveau mot de passe</label>
            <input
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              minLength={6}
              required
              className="w-full rounded-lg border border-[#CBD5E1] px-3 py-2 text-sm outline-none focus:border-[#2563EB]"
            />
          </div>
          <button
            type="submit"
            disabled={savingPwd}
            className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-[#0F1B35] py-2 text-sm font-semibold text-white hover:bg-[#1E293B] disabled:opacity-50"
          >
            <KeyRound className="h-4 w-4" />
            {savingPwd ? 'Modification...' : 'Changer le mot de passe'}
          </button>
        </form>
      </div>

      {/* Law 18-07 Notice */}
      <div className="flex items-start gap-3 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
        <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#2563EB]" />
        <p className="text-xs leading-relaxed text-[#475569]">
          <strong className="text-[#0F172A]">Protection des données personnelles (Loi algérienne 18-07) :</strong>{' '}
          les données d&apos;accès RFID et de présence collectées par le système sont strictement réservées au suivi pédagogique du département de Mathématiques et Informatique (FSEI, Université de Mostaganem). Toute consultation ou correction est journalisée.
        </p>
      </div>
    </div>
  );
}
