import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { canAtLeast, useAuth } from "../auth.jsx";
import { ErrorBox, ServicesTable, hhmmss } from "../components.jsx";
import { useNotify } from "../notify.jsx";

const LABEL = { start: "Iniciar", stop: "Parar", restart: "Reiniciar" };

// Texto da confirmação: servidor, serviço, ação e consequência (seção 4/5 do enunciado).
function confirmText(host, sv, action, impact) {
  const head = `${LABEL[action]} "${sv.name}" no servidor ${host}?\n\nEstado atual: ${sv.status}.`;
  if (action === "stop") return `${head}\n\nConsequência: ${impact || "o serviço fica indisponível até ser iniciado de novo."}`;
  if (action === "restart") return `${head}\n\nConsequência: conexões em andamento com ${sv.name} podem cair por alguns segundos.`;
  return `${head}\n\nO console confere o estado pelo systemd logo depois.`;
}

export default function Services() {
  const { user, expire } = useAuth();
  const { run } = useNotify();
  const canControl = canAtLeast(user, "operador");
  const [services, setServices] = useState(null);
  const [catalog, setCatalog] = useState(null);
  const [error, setError] = useState(null);
  const [updated, setUpdated] = useState(null);
  const [busy, setBusy] = useState(null); // "serviço:ação" em andamento
  const [msg, setMsg] = useState({ kind: "", text: "" });

  const load = useCallback(async () => {
    try {
      const d = await api("/services");
      setServices(d.services);
      setError(null);
      setUpdated(Date.now());
    } catch (e) {
      if (e.status === 401) expire();
      else setError(e); // mantém a última leitura, marcada como desatualizada
    }
  }, [expire]);

  useEffect(() => {
    load();
    api("/services/catalog").then(setCatalog).catch(() => setCatalog(null));
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, [load]);

  // Sem o sshd o console não alcança o Debian: nenhuma ação funciona até a recuperação automática.
  const sshDown = services?.some((sv) => sv.name === "ssh" && sv.status !== "ativo");

  const impactOf = (name) => catalog?.services.find((s) => s.name === name)?.impact_stop;
  const host = catalog?.host || "Debian";

  async function control(sv, action) {
    if (!window.confirm(confirmText(host, sv, action, impactOf(sv.name)))) return;
    setBusy(`${sv.name}:${action}`);
    setMsg({ kind: "", text: "" });
    try {
      const out = await run("Serviços", `${LABEL[action]} ${sv.name}`, () =>
        api("/services/control", { method: "POST", body: { service: sv.name, action } }),
        { verify: (r) => (r.verified ? null : `estado conferido: ${r.after.status} (esperado ${r.expected})`) }
      );
      if (out) {
        let text = `${sv.name}: ${out.before.status} → ${out.after.status}`;
        if (out.ssh_recovery_seconds) text += `. O SSH volta sozinho em ${out.ssh_recovery_seconds}s.`;
        setMsg({ kind: out.verified ? "ok" : "warn", text });
      }
    } catch (e) {
      if (e.status === 401) expire();
      else setMsg({ kind: "error", text: e.message });
    } finally {
      setBusy(null);
      load();
    }
  }

  const actions = canControl
    ? (sv) => (
        <span className="lab-actions">
          {["start", "restart", "stop"].map((a) => {
            const pointless = (a === "start" && sv.status === "ativo") || (a === "stop" && sv.status === "inativo");
            return (
              <button
                key={a}
                className={`secondary small${a === "stop" ? " danger" : ""}`}
                disabled={!!busy || pointless || sshDown || sv.status === "desconhecido"}
                onClick={() => control(sv, a)}
              >
                {busy === `${sv.name}:${a}` ? "…" : LABEL[a]}
              </button>
            );
          })}
        </span>
      )
    : null;

  return (
    <section className="card">
      <div className="dash-head">
        <h2>Serviços</h2>
        <span className="muted">{updated ? `Última atualização: ${hhmmss(updated)}` : "Carregando…"}</span>
      </div>
      <ErrorBox error={error} />
      {sshDown && (
        <div className="alert warn">
          O SSH está parado: o console administra o Debian por ele, então nenhuma ação funciona agora.
          O sshd volta sozinho em até {catalog?.ssh_recovery_seconds || 120} s depois de parado (recuperação
          automática); ou, no Debian, rode <code>sudo systemctl start ssh</code>.
        </div>
      )}
      {msg.text && <div className={`alert ${msg.kind}`}>{msg.text}</div>}
      {services && <ServicesTable services={services} dim={!!error} actions={actions} />}
      <p className="muted small">
        {canControl
          ? "Cada ação pede confirmação, é conferida no systemd logo depois e fica registrada na Auditoria. " +
            "Parar o ssh arma antes uma recuperação automática (o sshd volta sozinho em 2 min). " +
            "A configuração de DNS, DHCP e RADIUS é editada nas abas próprias."
          : "Perfil leitor: somente consulta. Iniciar, parar e reiniciar exigem perfil operador ou administrador."}
      </p>
    </section>
  );
}
