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
    setMessage(result.inserted ? `Added ${result.inserted} facts.` : 'All resume facts are already loaded.')
    await load()
  }

  return (
    <div className="page profile-page">
      <header className="page-head">
        <h1>Profile</h1>
        <button type="button" className="secondary" onClick={seed}>Load resume facts</button>
      </header>
      {error && <div className="notice error" role="alert">{error}</div>}
      {message && <p className="muted">{message}</p>}
      <form className="fact-form" onSubmit={add}>
        <div className="form-row">
          <div>
            <label htmlFor="category">Category</label>
            <select id="category" value={category} onChange={e => setCategory(e.target.value)}>
              {CATEGORIES.map(item => <option key={item} value={item}>{item}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="title">Title</label>
            <input id="title" value={title} onChange={e => setTitle(e.target.value)} required />
          </div>
        </div>
        <label htmlFor="content">Fact</label>
        <textarea id="content" rows={3} value={content} onChange={e => setContent(e.target.value)} required />
        <button className="primary" disabled={!title.trim() || !content.trim()}>Add</button>
      </form>
      <table className="fact-table">
        <thead>
          <tr>
            <th>Category</th>
            <th>Fact</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {facts.slice().sort((a, b) => CATEGORIES.indexOf(a.category) - CATEGORIES.indexOf(b.category) || a.title.localeCompare(b.title)).map(fact => (
            <tr key={fact.id}>
              <td className="fact-cat">{fact.category}</td>
              <td>
                <strong>{fact.title}</strong>
                <div>{fact.content}</div>
              </td>
              <td><button type="button" className="text-button" onClick={() => remove(fact.id)}>Remove</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
