import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { api, Application } from '../api'

export const STATUSES: { id: Application['status']; label: string }[] = [
  { id: 'saved', label: 'Saved' },
  { id: 'applied', label: 'Applied' },
  { id: 'interview', label: 'Interview' },
  { id: 'offer', label: 'Offer' },
  { id: 'rejected', label: 'Rejected' },
]

export function deadlineBadge(deadline: string | null) {
  if (!deadline) return null
  const day = deadline.slice(0, 10)
  const due = new Date(day + 'T00:00:00')
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const days = Math.round((due.getTime() - today.getTime()) / 86400000)
  const label = days < 0 ? `${Math.abs(days)}d overdue` : days === 0 ? 'Due today' : days === 1 ? 'Due tomorrow' : `Due in ${days}d`
  const tone = days < 0 ? 'overdue' : days <= 7 ? 'soon' : 'later'
  return { label: `${label} · ${day.slice(5)}`, tone }
}

export function BoardPage() {
  const navigate = useNavigate()
  const [items, setItems] = useState<Application[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  async function load() {
    try {
      setItems(await api.applications())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load applications.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  async function move(id: string, status: Application['status']) {
    setItems(current => current.map(item => item.id === id ? { ...item, status } : item))
    try {
      const updated = await api.updateApplication(id, { status })
      setItems(current => current.map(item => item.id === id ? updated : item))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update status.')
      await load()
    }
  }

  return (
    <div className="page board-page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Applications</p>
          <h1>Board</h1>
        </div>
        <Link className="primary" to="/applications/new"><Plus size={16}/>Add application</Link>
      </header>
      {error && <div className="notice error" role="alert">{error}</div>}
      {loading ? <p className="muted">Loading applications…</p> : (
        <div className="kanban">
          {STATUSES.map(column => {
            const cards = items.filter(item => item.status === column.id)
            return (
              <section
                key={column.id}
                className="kanban-column"
                onDragOver={event => event.preventDefault()}
                onDrop={event => {
                  const id = event.dataTransfer.getData('text/application-id')
                  if (id) move(id, column.id)
                }}
              >
                <header>
                  <h2>{column.label}</h2>
                  <span>{cards.length}</span>
                </header>
                {cards.length === 0 && <p className="empty-column">Drop a card here</p>}
                {cards.map(card => {
                  const badge = deadlineBadge(card.deadline)
                  return (
                    <article
                      key={card.id}
                      className="kanban-card"
                      draggable
                      onDragStart={event => event.dataTransfer.setData('text/application-id', card.id)}
                      onClick={() => navigate(`/applications/${card.id}`)}
                    >
                      <strong>{card.company}</strong>
                      <span>{card.role}</span>
                      {card.location && <span className="muted">{card.location}</span>}
                      <div className="card-meta">
                        {badge && <span className={`deadline-badge ${badge.tone}`}>{badge.label}</span>}
                        {card.fit_score != null && (
                          <span className={`fit-chip ${card.fit_label || ''}`}>{card.fit_score.toFixed(0)} · {card.fit_label}</span>
                        )}
                      </div>
                    </article>
                  )
                })}
              </section>
            )
          })}
        </div>
      )}
    </div>
  )
}
