import { FormEvent, useEffect, useState } from 'react'
import { api, Fact } from '../api'

const CATEGORIES = ['summary', 'experience', 'education', 'skill', 'project', 'certification', 'other']

export function ProfilePage() {
  const [facts, setFacts] = useState<Fact[]>([])
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [category, setCategory] = useState('skill')
  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')

  async function load() {
    try {
      setFacts(await api.facts())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load profile facts.')
    }
  }

  useEffect(() => { load() }, [])

  async function add(event: FormEvent) {
    event.preventDefault()
    setError('')
    try {
      const created = await api.createFact({ category, title, content, source: 'user' })
      setFacts(current => [...current, created])
      setTitle('')
      setContent('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add that fact.')
    }
  }

  async function remove(id: string) {
    await api.deleteFact(id)
    setFacts(current => current.filter(item => item.id !== id))
  }

  async function seed() {
    setError('')
    const result = await api.seedFacts()
    setMessage(`Loaded ${result.inserted} missing resume facts (${result.already_present} already present).`)
    await load()
  }

  return (
    <div className="page profile-page">
      <header className="page-head">
        <div>
          <p className="eyebrow">Source of truth</p>
          <h1>Profile facts</h1>
        </div>
        <button className="secondary" onClick={seed}>Load resume facts</button>
      </header>
      <p className="intro">Fit quotes must come from these facts, verbatim. Only add experience you actually have. The built-in seed is copied from the published resume; it does not invent anything.</p>
      {error && <div className="notice error" role="alert">{error}</div>}
      {message && <div className="notice">{message}</div>}
      <form className="fact-form" onSubmit={add}>
        <label htmlFor="category">Category</label>
        <select id="category" value={category} onChange={e => setCategory(e.target.value)}>
          {CATEGORIES.map(item => <option key={item} value={item}>{item}</option>)}
        </select>
        <label htmlFor="title">Title</label>
        <input id="title" value={title} onChange={e => setTitle(e.target.value)} required />
        <label htmlFor="content">Fact (quoted exactly as you want evidence to appear)</label>
        <textarea id="content" rows={4} value={content} onChange={e => setContent(e.target.value)} required />
        <button className="primary" disabled={!title.trim() || !content.trim()}>Add fact</button>
      </form>
      <div className="fact-list">
        {facts.map(fact => (
          <article key={fact.id}>
            <header>
              <span className="kind">{fact.category}</span>
              <strong>{fact.title}</strong>
              <button className="text-button" onClick={() => remove(fact.id)}>Remove</button>
            </header>
            <p>{fact.content}</p>
            <p className="muted">{fact.source}</p>
          </article>
        ))}
      </div>
    </div>
  )
}
