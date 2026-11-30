import { NavLink, Outlet } from 'react-router-dom'
import { Columns, FileText, MessageSquare, UserRound } from 'lucide-react'
import { useAuth } from '../auth'

export function AppShell() {
  const { user, signOut } = useAuth()
  return (
    <div className="copilot-shell">
      <aside className="sidebar">
        <a className="wordmark" href="/" aria-label="Deezy home">Deezy<span className="version">copilot</span></a>
        <nav aria-label="Job hunt">
          <NavLink to="/" end><Columns size={17}/>Board</NavLink>
          <NavLink to="/applications/new"><FileText size={17}/>New application</NavLink>
          <NavLink to="/profile"><UserRound size={17}/>Profile facts</NavLink>
          <NavLink to="/assistant"><MessageSquare size={17}/>Assistant</NavLink>
        </nav>
        <div className="sidebar-foot">
          <span>{user?.name || user?.email}</span>
          <button className="text-button" onClick={() => signOut()}>Sign out</button>
        </div>
      </aside>
      <div className="main-shell">
        <Outlet />
      </div>
    </div>
  )
}
