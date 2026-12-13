/** ML / DL screening on the platform API (/ml). Results are vigilance signals for a human, never diagnoses. */
import { apiRequest } from "./httpClient";
import type { MlResult } from "./orchestratorApi";

export interface MlInfo { model_version: string; n_features: number; stage1: { model: string; threshold: number };
  stage2: { model: string; classes: string[]; thresholds: Record<string, number> }; explanations: string; note: string }

export const mlApi = {
  info: () => apiRequest<MlInfo>("/ml/info"),
  screenStudent: (studentId: string) => apiRequest<MlResult>(`/ml/students/${encodeURIComponent(studentId)}/screen`),
  demo: (n = 10) => apiRequest<MlResult[]>(`/ml/demo?n=${n}`),
};
