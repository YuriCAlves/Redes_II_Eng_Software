import { useState } from "react";
import { useAuth } from "../auth.jsx";
import { Logo } from "../icons.jsx";

export default function Login() {
  const { login, sessionExpired } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(username, password);
    } catch (err) {
      setError(err.status === 401 ? "Usuário ou senha inválidos." : err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-wrap">
      <div className="login-panel">
        <div className="login-brand">
          <Logo size={44} />
          <h1>Console N2</h1>
          <p>Administração de serviços de rede</p>
          <ul className="login-stack">
            <li><span className="dot ok" />DNS · BIND9</li>
            <li><span className="dot ok" />DHCP · Kea</li>
            <li><span className="dot ok" />RADIUS · FreeRADIUS</li>
            <li><span className="dot warn" />Laboratório · VirtualBox</li>
          </ul>
          <span className="login-foot">IFCE · Engenharia de Software · Redes II</span>
        </div>
        <form className="login" onSubmit={submit}>
          <h2>Entrar</h2>
          <p className="muted small">Acesso restrito à rede do laboratório.</p>

          {sessionExpired && <div className="alert warn">Sua sessão expirou. Entre novamente.</div>}
          {error && <div className="alert error">{error}</div>}

          <label>
            Usuário
            <input value={username} onChange={(e) => setUsername(e.target.value)} autoFocus required autoComplete="username" />
          </label>
          <label>
            Senha
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" />
          </label>
          <button type="submit" disabled={busy}>
            {busy ? "Entrando…" : "Entrar"}
          </button>
        </form>
      </div>
    </div>
  );
}
