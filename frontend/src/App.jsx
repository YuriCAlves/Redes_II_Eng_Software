import { Navigate, NavLink, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { Icon, Logo } from "./icons.jsx";
import { useAuth } from "./auth.jsx";
import { CommBadge, OperationsPanel, Toasts } from "./notify.jsx";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Services from "./pages/Services.jsx";
import Files from "./pages/Files.jsx";
import Email from "./pages/Email.jsx";
import Ssh from "./pages/Ssh.jsx";
import Logs from "./pages/Logs.jsx";
import Dns from "./pages/Dns.jsx";
import Dhcp from "./pages/Dhcp.jsx";
import Audit from "./pages/Audit.jsx";
import Lab from "./pages/Lab.jsx";
import Radius from "./pages/Radius.jsx";

export const TABS = [
  { path: "/visao-geral", label: "Visão Geral", icon: "overview", group: "Monitoramento", element: <Dashboard /> },
  { path: "/servicos", label: "Serviços", icon: "services", group: "Monitoramento", element: <Services /> },
  { path: "/logs", label: "Logs", icon: "logs", group: "Monitoramento", element: <Logs /> },
  { path: "/auditoria", label: "Auditoria", icon: "audit", group: "Monitoramento", element: <Audit /> },
  { path: "/arquivos", label: "Arquivos", icon: "files", group: "Serviços da N1", element: <Files /> },
  { path: "/email", label: "E-mail", icon: "mail", group: "Serviços da N1", element: <Email /> },
  { path: "/ssh", label: "SSH", icon: "ssh", group: "Serviços da N1", element: <Ssh /> },
  { path: "/dns", label: "DNS", icon: "dns", group: "Infraestrutura N2", element: <Dns /> },
  { path: "/dhcp", label: "DHCP", icon: "dhcp", group: "Infraestrutura N2", element: <Dhcp /> },
  { path: "/laboratorio", label: "Laboratório", icon: "lab", group: "Infraestrutura N2", element: <Lab /> },
  { path: "/radius", label: "RADIUS", icon: "radius", group: "Infraestrutura N2", element: <Radius /> },
];
const GROUPS = [...new Set(TABS.map((t) => t.group))];

function Layout() {
  const { user, logout } = useAuth();
  const { pathname } = useLocation();
  const current = TABS.find((t) => pathname.startsWith(t.path));
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <Logo />
          <div>
            <strong>Console N2</strong>
            <span>Redes II · IFCE</span>
          </div>
        </div>
        <nav>
          {GROUPS.map((g) => (
            <div key={g} className="nav-group">
              <span className="nav-title">{g}</span>
              {TABS.filter((t) => t.group === g).map((t) => (
                <NavLink key={t.path} to={t.path} className={({ isActive }) => (isActive ? "active" : "")}>
                  <Icon name={t.icon} />
                  {t.label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-foot">
          <span className="host-dot" /> debian · 192.168.100.10
        </div>
      </aside>
      <div className="content">
        <header className="topbar">
          <div className="crumb">
            <span className="muted">{current?.group}</span>
            <span className="sep">/</span>
            <strong>{current?.label}</strong>
          </div>
          <CommBadge />
          <div className="user">
            <span className="avatar">{user.username.slice(0, 1).toUpperCase()}</span>
            <span className="who">
              {user.username}
              <em className={`badge ${user.role}`}>{user.role}</em>
            </span>
            <button className="ghost" onClick={logout} title="Sair">
              <Icon name="logout" size={16} /> Sair
            </button>
          </div>
        </header>
        <main>
          <Outlet />
          <OperationsPanel />
        </main>
      </div>
      <Toasts />
    </div>
  );
}

function Protected() {
  const { user, loading } = useAuth();
  if (loading) return <p className="center">Carregando…</p>;
  if (!user) return <Navigate to="/login" replace />;
  return <Layout />;
}

export default function App() {
  const { user } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/visao-geral" replace /> : <Login />} />
      <Route element={<Protected />}>
        {TABS.map((t) => (
          <Route key={t.path} path={t.path} element={t.element} />
        ))}
      </Route>
      <Route path="*" element={<Navigate to="/visao-geral" replace />} />
    </Routes>
  );
}
