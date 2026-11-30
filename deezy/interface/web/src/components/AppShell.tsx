import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth'

export function AppShell() {
  const { user, signOut } = useAuth()
  return (
    <div className="app-shell">
      <aside className="app-sidebar">
        <a className="app-wordmark" href="/" aria-label="Deezy home">Deezy</a>
        <nav aria-label="Main">
          <NavLink to="/" end>Applications</NavLink>
          <NavLink to="/applications/new">Add</NavLink>
          <NavLink to="/profile">Profile</NavLink>
          <NavLink to="/assistant">Assistant</NavLink>
        </nav>
        <div className="app-sidebar-foot">
          <span>{user?.name || user?.email}</span>
          <button type="button" onClick={() => signOut()}>Sign out</button>
        </div>
      </aside>
      <div className="app-main">
        <Outlet />
      </div>
    </div>
  )
}
