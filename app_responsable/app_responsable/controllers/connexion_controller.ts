import express from 'express';
import { creerSession, detruireSession, getSession } from '../../commun/utils/session.ts';
import { authentifierAdmin } from '../../app_admin/services/authentification_service.ts';
import { authentifierResponsable } from '../services/authentification_service.ts';

export function createConnexionController() {
  const router = express.Router();

  router.get('/me', (req, res) => {
    const entry = getSession(req);
    res.json({ compte: entry?.compte ?? null });
  });

  router.post('/logout', (req, res) => {
    detruireSession(req, res);
    res.json({ ok: true });
  });

  router.post('/responsable/login', (req, res) => {
    const username = String(req.body?.username ?? '').trim();
    const password = String(req.body?.password ?? '');
    const result = authentifierResponsable(username, password);
    if (result.compte) creerSession(res, result.compte);
    res.status(result.status).json(result.body);
  });

  router.post('/admin/login', (req, res) => {
    const username = String(req.body?.username ?? '').trim();
    const password = String(req.body?.password ?? '');
    const result = authentifierAdmin(username, password);
    if (result.compte) creerSession(res, result.compte);
    res.status(result.status).json(result.body);
  });

  return router;
}
