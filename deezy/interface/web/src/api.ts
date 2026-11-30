export type User = { id: string; email: string; name: string; created_at: string }
export type Fact = {
  id: string
  category: string
  title: string
  content: string
  source: string
  created_at: string
  updated_at: string
}
export type Requirement = { id: string; text: string; kind: 'must_have' | 'nice_to_have' }
export type Assessment = {
  id: string
  requirement_id: string
  status: 'met' | 'partial' | 'missing'
  evidence_quote: string
  notes: string
  requirement?: Requirement | null
}
export type Application = {
  id: string
  company: string
  role: string
  status: 'saved' | 'applied' | 'interview' | 'offer' | 'rejected'
  deadline: string | null
  location: string
  url: string
  jd: string
  fit_score: number | null
  fit_label: string | null
  analysis_mode: string | null
  created_at: string
  updated_at: string
  requirements: Requirement[]
  assessments: Assessment[]
}
export type AnalyzeResult = {
  application: Application
  analysis_mode: string
  model: string | null
  warning: string | null
  score: number
  label: string
  coverage: number | null
  similarity: number
  experience: number | null
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const response = await fetch(path, { ...init, headers, credentials: 'include' })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = typeof data.detail === 'string'
      ? data.detail
      : Array.isArray(data.detail)
        ? data.detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join(' ')
        : 'This request could not be completed.'
    throw new Error(detail)
  }
  return data as T
}

export const api = {
  me: () => request<User>('/api/copilot/auth/me'),
  register: (body: { email: string; password: string; name: string }) =>
    request<User>('/api/copilot/auth/register', { method: 'POST', body: JSON.stringify(body) }),
  login: (body: { email: string; password: string }) =>
    request<User>('/api/copilot/auth/login', { method: 'POST', body: JSON.stringify(body) }),
  logout: () => request<{ ok: boolean }>('/api/copilot/auth/logout', { method: 'POST' }),
  facts: () => request<Fact[]>('/api/copilot/profile/facts'),
  createFact: (body: Partial<Fact>) => request<Fact>('/api/copilot/profile/facts', { method: 'POST', body: JSON.stringify(body) }),
  updateFact: (id: string, body: Partial<Fact>) =>
    request<Fact>(`/api/copilot/profile/facts/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  deleteFact: (id: string) => request<{ ok: boolean }>(`/api/copilot/profile/facts/${id}`, { method: 'DELETE' }),
  seedFacts: () => request<{ inserted: number; already_present: number; total: number }>('/api/copilot/profile/seed', { method: 'POST' }),
  applications: () => request<Application[]>('/api/copilot/applications'),
  application: (id: string) => request<Application>(`/api/copilot/applications/${id}`),
  createApplication: (body: Partial<Application>) =>
    request<Application>('/api/copilot/applications', { method: 'POST', body: JSON.stringify(body) }),
  updateApplication: (id: string, body: Record<string, unknown>) =>
    request<Application>(`/api/copilot/applications/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  deleteApplication: (id: string) => request<{ ok: boolean }>(`/api/copilot/applications/${id}`, { method: 'DELETE' }),
  analyze: (id: string, jd?: string) =>
    request<AnalyzeResult>(`/api/copilot/applications/${id}/analyze`, { method: 'POST', body: JSON.stringify(jd ? { jd } : {}) }),
}
