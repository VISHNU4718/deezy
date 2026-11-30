import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, Application } from '../api'

export const STATUSES: { id: Application['status']; label: string }[] = [
  { id: 'saved', label: 'Saved' },
  { id: 'applied', label: 'Applied' },
  { id: 'interview', label: 'Interview' },
  { id: 'offer', label: 'Offer' },
  { id: 'rejected', label: 'Rejected' },
]

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

export function deadlineBadge(deadline: string | null) {
  if (!deadline) return null
  const day = deadline.slice(0, 10)
  const due = new Date(day + 'T00:00:00')
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const days = Math.round((due.getTime() - today.getTime()) / 86400000)
  const dateLabel = `${Number(day.slice(8, 10))} ${MONTHS[Number(day.slice(5, 7)) - 1]}`
  const label = days < 0 ? `${Math.abs(days)}d overdue` : days === 0 ? 'Today' : days === 1 ? 'Tomorrow' : dateLabel
  const tone = days < 0 ? 'overdue' : days <= 7 ? 'soon' : 'later'
  return { label, tone }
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
        <h1>Applications</h1>
        <Link className="primary" to="/applications/new">Add</Link>
      </header>
      {error && <div className="notice error" role="alert">{error}</div>}
      {loading ? <p className="muted">Loading…</p> : (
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
                      <span className="card-role">{card.role}</span>
                      <div className="card-meta">
                        {badge && <span className={`deadline ${badge.tone}`}>{badge.label}</span>}
                        {card.fit_score != null && (
                          <span className={`fit ${card.fit_label || ''}`}>Fit: {Math.round(card.fit_score)}%</span>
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
