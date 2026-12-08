import type {
  AnalyticsResponse,
  DashboardResponse,
  ExplanationResponse,
  InvestigationResponse,
  Recommendation,
  RecommendationStatus,
  RiskLevel,
  UploadResponse,
  VehicleSummary,
} from '../types';

const API_BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      ...(options?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...options?.headers,
    },
    ...options,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) detail = String(errBody.detail);
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getDashboard(location?: string, category?: string): Promise<DashboardResponse> {
    const params = new URLSearchParams();
    if (location && location !== 'All') params.set('location', location);
    if (category && category !== 'All') params.set('category', category);
    const qs = params.toString();
    return request<DashboardResponse>(`/dashboard${qs ? `?${qs}` : ''}`);
  },

  getVehicles(paramsObj: {
    search?: string;
    risk_level?: string;
    location?: string;
    category?: string;
    investigation_status?: string;
    sort_by?: string;
    sort_dir?: string;
  }): Promise<VehicleSummary[]> {
    const params = new URLSearchParams();
    Object.entries(paramsObj).forEach(([k, v]) => {
      if (v && v !== 'All') params.set(k, v);
    });
    const qs = params.toString();
    return request<VehicleSummary[]>(`/vehicles${qs ? `?${qs}` : ''}`);
  },

  getInvestigation(vehicleId: string): Promise<InvestigationResponse> {
    return request<InvestigationResponse>(`/vehicles/${encodeURIComponent(vehicleId)}/investigation`);
  },

  getExplanation(vehicleId: string): Promise<ExplanationResponse> {
    return request<ExplanationResponse>(`/vehicles/${encodeURIComponent(vehicleId)}/explanation`);
  },

  getRecommendations(paramsObj?: {
    status?: string;
    priority?: string;
    vehicle_id?: string;
  }): Promise<Recommendation[]> {
    const params = new URLSearchParams();
    if (paramsObj) {
      Object.entries(paramsObj).forEach(([k, v]) => {
        if (v && v !== 'All') params.set(k, v);
      });
    }
    const qs = params.toString();
    return request<Recommendation[]>(`/recommendations${qs ? `?${qs}` : ''}`);
  },

  createRecommendation(payload: {
    vehicle_id: string;
    action_type: string;
    priority: RiskLevel;
    reason: string;
    assigned_to?: string;
    notes?: string;
  }): Promise<Recommendation> {
    return request<Recommendation>('/recommendations', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  updateRecommendation(
    id: number,
    payload: {
      status?: RecommendationStatus;
      priority?: RiskLevel;
      assigned_to?: string;
      notes?: string;
    }
  ): Promise<Recommendation> {
    return request<Recommendation>(`/recommendations/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  getAnalytics(): Promise<AnalyticsResponse> {
    return request<AnalyticsResponse>('/analytics');
  },

  getTeamMembers(): Promise<{ team_members: string[] }> {
    return request<{ team_members: string[] }>('/team');
  },

  uploadInventoryCsv(file: File): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    return request<UploadResponse>('/data/upload', {
      method: 'POST',
      body: formData,
    });
  },
};
