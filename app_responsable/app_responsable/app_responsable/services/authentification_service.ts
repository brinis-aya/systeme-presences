import bcrypt from 'bcryptjs';
import type { ComptePublic } from '../../commun/models/index.ts';
import { responsableRepository } from '../../commun/repositories/responsable_repository.ts';
import { toComptePublic } from '../../commun/utils/securite.ts';

export function authentifierResponsable(username: string, password: string): {
  status: number;
  body: { statut: string; message: string; compte?: ComptePublic };
  compte?: ComptePublic;
} {
  if (!username || !password) {
    return { status: 400, body: { statut: 'CHAMPS_VIDES', message: 'Veuillez remplir tous les champs' } };
  }
  const user = responsableRepository.trouverParUsername(username);
  if (!user || !bcrypt.compareSync(password, user.mot_de_passe)) {
    return { status: 401, body: { statut: 'REFUSE', message: "Nom d'utilisateur ou mot de passe incorrect" } };
  }
  const compte = toComptePublic('responsable', user);
  return { status: 200, body: { statut: 'REUSSI', message: 'Connexion réussie!', compte }, compte };
}
