import { apiClient } from './axios';
import type { IntakeCreate, IntakeResult } from '../types/api';
import type { MedicalRecord } from '../types';

/** Piece 1 — synthetic symptom/HPI intake (deterministic safety triage). */
export const intakeApi = {
  submit: (payload: IntakeCreate) =>
    apiClient.post<IntakeResult>('/intake', payload).then((r) => r.data),

  list: () =>
    apiClient.get<MedicalRecord[]>('/intake').then((r) => r.data),

  getById: (id: number) =>
    apiClient.get<IntakeResult>(`/intake/${id}`).then((r) => r.data),
};
