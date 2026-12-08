# ADR-001 — Comunicação remota por SSH "self-loopback" com sudoers mínimo, não um agente novo

**Status:** aceita · **Data:** novembro de 2026 · **Responsável:** Yuri Carlos Alves

**Contexto:** o console já roda no próprio Debian e usa SSH de volta para si mesmo (`ssh_client.py`)
para separar o processo web (sem privilégios) de ações que exigem root, usando `sudo -n` com regras
estreitas por comando (padrão usado desde o CP5, para `hostnamectl`).

**Alternativas consideradas:** (a) um agente HTTP local rodando como root, (b) dar sudo irrestrito
ao usuário do backend, (c) reusar o padrão SSH existente.

**Escolha:** (c). **Justificativa:** o enunciado exige "conta técnica de privilégio mínimo" e proíbe
"sudo irrestrito"; reaproveitar `ssh_client.py` (já testado, já com `RejectPolicy` de host key) para
DNS e DHCP evita duplicar lógica de conexão/erro e mantém um único ponto de auditoria de comandos
remotos. **Consequência:** todo comando remoto novo (DNS/DHCP) é uma lista fixa de argumentos —
nunca uma string concatenada com entrada do usuário — igual ao que já existia para hostname/logs.
