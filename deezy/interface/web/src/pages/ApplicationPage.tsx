import { FormEvent, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, AnalyzeResult, Application } from '../api'
import { deadlineBadge, STATUSES } from './BoardPage'

const empty: Partial<Application> = {
  company: '',
  role: '',
  status: 'saved',
  deadline: '',
  location: 'Hyderabad',
  url: '',
  jd: '',
}

export function ApplicationPage() {
  const { id } = useParams()
  const isNew = !id || id === 'new'
  const navigate = useNavigate()
  const [form, setForm] = useState(empty)
  const [application, setApplication] = useState<Application | null>(null)
  const [analysis, setAnalysis] = useState<AnalyzeResult | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)

  useEffect(() => {
    if (isNew) return
    api.application(id).then(item => {
      setApplication(item)
      setForm({
        company: item.company,
        role: item.role,
        status: item.status,
        deadline: item.deadline || '',
        location: item.location,
        url: item.url,
        jd: item.jd,
      })
    }).catch(err => setError(err instanceof Error ? err.message : 'Could not load the application.'))
  }, [id, isNew])

  function set<K extends keyof typeof form>(key: K, value: (typeof form)[K]) {
    setForm(current => ({ ...current, [key]: value }))
  }

  async function save(event?: FormEvent) {
    event?.preventDefault()
    setBusy(true)
    setError('')
    try {
      const payload = {
        company: form.company,
        role: form.role,
        status: form.status,
        location: form.location,
        url: form.url,
        jd: form.jd,
        deadline: form.deadline || null,
        ...(isNew ? {} : { clear_deadline: !form.deadline }),
      }
      if (isNew) {
        const created = await api.createApplication(payload)
        navigate(`/applications/${created.id}`, { replace: true })
        return created
      }
      const updated = await api.updateApplication(id!, payload)
      setApplication(updated)
      return updated
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save.')
      return null
    } finally {
      setBusy(false)
    }
  }

  async function analyze() {
    setAnalyzing(true)
    setError('')
    try {
      let appId = id
      if (isNew || form.jd !== application?.jd) {
        const saved = await save()
        if (!saved) return
        appId = saved.id
      }
      const result = await api.analyze(appId!)
      setAnalysis(result)
      setApplication(result.application)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not score this job description.')
    } finally {
      setAnalyzing(false)
    }
  }

  async function remove() {
    if (!id || isNew) return
    if (!confirm('Delete this application?')) return
    await api.deleteApplication(id)
    navigate('/')
  }

  const current = analysis?.application || application
  const badge = deadlineBadge(form.deadline || null)
  const requirements = current?.requirements || []
  const assessments = current?.assessments || []

  return (
    <div className="page application-page">
      <header className="page-head">
        <h1>
          <Link to="/">Applications</Link>
          <span className="crumb">/</span>
          {isNew ? 'Add' : form.company || 'Application'}
        </h1>
        {!isNew && <button type="button" className="text-button" onClick={remove}>Delete</button>}
      </header>
      {error && <div className="notice error" role="alert">{error}</div>}
      <div className="application-grid">
        <form className="application-form" onSubmit={save}>
          <label htmlFor="company">Company</label>
          <input id="company" value={form.company || ''} onChange={e => set('company', e.target.value)} required />
          <label htmlFor="role">Role</label>
          <input id="role" value={form.role || ''} onChange={e => set('role', e.target.value)} required />
          <div className="form-row">
            <div>
              <label htmlFor="status">Status</label>
              <select id="status" value={form.status || 'saved'} onChange={e => set('status', e.target.value as Application['status'])}>
                {STATUSES.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="deadline">Deadline</label>
              <input id="deadline" type="date" value={form.deadline || ''} onChange={e => set('deadline', e.target.value)} />
              {badge && <span className={`deadline ${badge.tone}`}>{badge.label}</span>}
            </div>
          </div>
          <label htmlFor="location">Location</label>
          <input id="location" value={form.location || ''} onChange={e => set('location', e.target.value)} />
          <label htmlFor="url">URL</label>
          <input id="url" type="url" placeholder="https://" value={form.url || ''} onChange={e => set('url', e.target.value)} />
          <label htmlFor="jd">Job description</label>
          <textarea id="jd" rows={14} value={form.jd || ''} onChange={e => set('jd', e.target.value)} />
          <div className="form-actions">
            <button className="primary" disabled={busy}>{busy ? 'Saving…' : 'Save'}</button>
            <button type="button" className="secondary" disabled={analyzing || !(form.jd || '').trim()} onClick={analyze}>
              {analyzing ? 'Scoring…' : 'Score'}
            </button>
          </div>
        </form>
        <FitPanel application={current} analysis={analysis} requirements={requirements} assessments={assessments} />
      </div>
    </div>
  )
}

function shortenWarning(warning: string | null | undefined) {
  if (!warning) return ''
  if (/no llm key/i.test(warning) || /no key is configured/i.test(warning)) return 'No model key — used the built-in extractor.'
  return warning
}

function truncate(text: string, length = 72) {
  const trimmed = text.replace(/\s+/g, ' ').trim()
  return trimmed.length <= length ? trimmed : trimmed.slice(0, length).trimEnd() + '…'
}


function uniqueMissing(items: string[]) {
  const labels: string[] = []
  const seen = new Set<string>()
  for (const raw of items) {
    const text = raw.replace(/^(preferred|nice to have):\s*/i, '').trim()
    const key = text.toLowerCase()
    if (!key || seen.has(key)) continue
    seen.add(key)
    labels.push(text)
  }
  return labels
}

function FitPanel({
  application,
  analysis,
  requirements,
  assessments,
}: {
  application: Application | null
  analysis: AnalyzeResult | null
  requirements: Application['requirements']
  assessments: Application['assessments']
}) {
  if (!application?.fit_score && !analysis) {
    return (
      <section className="fit-panel">
        <h2>Fit</h2>
        <p className="muted">Paste a job description, then Score.</p>
      </section>
    )
  }
  const score = analysis?.score ?? application?.fit_score
  const mode = analysis?.analysis_mode ?? application?.analysis_mode
  const byId = new Map(requirements.map(item => [item.id, item]))
  const missing = uniqueMissing(
    assessments
      .filter(item => item.status === 'missing')
      .map(item => (item.requirement || byId.get(item.requirement_id))?.text)
      .filter((text): text is string => Boolean(text)),
  )
  const warning = shortenWarning(analysis?.warning)

  return (
    <section className="fit-panel">
      <h2>Fit: {score != null ? `${Math.round(score)}%` : '—'}</h2>
      {missing.length > 0 && <p className="fit-missing">Missing: {missing.join(', ')}</p>}
      {mode === 'fallback' && warning && <p className="muted">{warning}</p>}
      <table className="fit-table">
        <thead>
          <tr>
            <th>Requirement</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {assessments.map(item => {
            const req = item.requirement || byId.get(item.requirement_id)
            const quote = item.evidence_quote?.trim()
            return (
              <tr key={item.id}>
                <td>
                  <div className="req-text">
                    {req?.text}
                    {req?.kind === 'nice_to_have' && <span className="req-kind">nice</span>}
                  </div>
                  {quote && (
                    <details>
                      <summary>{truncate(quote)}</summary>
                      {quote}
                    </details>
                  )}
                </td>
                <td className={`fit-status ${item.status}`}>{item.status}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </section>
  )
}
