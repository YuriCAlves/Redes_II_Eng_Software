# Plano dos incrementos finais (Projeto Final N2 — Parte 2)

Este documento cobre os quatro incrementos obrigatórios da seção 8 do enunciado, todos
implementados e testados nas VMs, e o registro do serviço exclusivo.

## 1. Status atual

| Incremento | Status | Onde está o código |
|---|---|---|
| 1 — DNS (BIND 9) | ✅ implementado e testado | `backend/app/dns_client.py`, `routers/dns.py`, `tests/test_dns.py`, `frontend/src/pages/Dns.jsx` |
| 2 — DHCP (Kea) | ✅ implementado e testado | `backend/app/dhcp_client.py`, `routers/dhcp.py`, `tests/test_dhcp.py`, `frontend/src/pages/Dhcp.jsx` |
| Auditoria persistente (7.3) | ✅ implementado | `backend/app/audit.py`, `routers/audit.py`, `frontend/src/pages/Audit.jsx` |
| 3 — Laboratório virtual | ✅ implementado; testado com agente simulado e nas VMs reais (08/12/2026) | `backend/app/lab.py`, `labvm_client.py`, `routers/lab.py`, `tests/test_lab.py`, `labagent/`, `frontend/src/pages/Lab.jsx`; roteiro em `docs/laboratorio-virtual.md` |
| 4 — Serviço exclusivo (RADIUS) | ✅ implementado e testado nas VMs (T-EXT-01/02) | `backend/app/radius_client.py`, `radius_hash.py`, `routers/radius.py`, `tests/test_radius.py`, `frontend/src/pages/Radius.jsx`, `deploy/freeradius/`; roteiro em `docs/radius.md` |

## 2. Decisões de arquitetura (ADRs)

As decisões estão em [`docs/adr/`](adr/README.md), um arquivo por ADR (ADR-001 a ADR-007).

## 3. Rastreabilidade (exemplo, formato da seção 9.1)

| Requisito | Componente | Teste | Evidência |
|---|---|---|---|
| RF-DNS-01 — criar registro pelo painel | `dns_client.create_record` + `routers/dns.py` | `test_create_record_applies_and_versions` | consulta do Ubuntu (`dig`) + evento em `/api/audit` |
| RF-DNS-02 — recusar registro inválido | `dns_client.validate_*` | `test_invalid_*` (test_dns.py) | resposta 400 no painel |
| RF-DHCP-01 — reservar IP por MAC | `dhcp_client.create_reservation` | `test_create_reservation_applies_and_versions` | concessão renovada no Ubuntu bate com a reserva |
| RF-DHCP-02 — recusar IP de infraestrutura | `dhcp_client.validate_ip_in_subnet` | `test_ip_must_be_in_subnet_and_not_infra` | resposta 400 no painel |
| RF-VDI-01 — criar desktop a partir da base com perfil e dono | `lab.request_instance` + `_Step.on_em_criacao` + agente `clone/configure` | `test_full_flow_until_ready_and_access`, `test_clone_marks_vm_and_is_idempotent` | aba Laboratório + `VBoxManage list vms` + `hostnamectl` no desktop |
| RF-VDI-02 — reservar capacidade e respeitar cota, sem duplicar | `lab.request_instance` (BEGIN IMMEDIATE, `op_id`) | `test_concurrent_requests_never_exceed_capacity`, `test_concurrent_duplicate_op_creates_one`, `test_quota_per_user` | recusa auditada como `negado` |
| RF-VDI-03 — retomar tarefa após falha do agente/backend | `_Step.run` + `find_by_op` | `test_clone_timeout_checks_host_before_retrying`, `test_agent_down_then_back`, `test_backend_restart_reconciles` | transições da tarefa na aba |
| RF-VDI-04 — acesso só do proprietário; exclusão preserva base | `lab.authorize`, `lab.access`, agente `managed_info` | `test_other_user_cannot_see_or_access`, `test_never_touches_base_or_unmanaged_vms` | 403 auditado; base em `list vms` |
| RF-EXT-01 — gerenciar NAS, políticas e usuários pelo painel | `radius_client.create_client/save_policy/create_user` | `test_create_client_and_user_applies_and_versions`, `test_render_users_and_clients` | `ssh maria@ubuntu` aceito; aba RADIUS |
| RF-EXT-02 — autenticação aceita/negada e contabilização | FreeRADIUS + `parse_auth_log`, `sessions_from_detail` | `test_parse_auth_log`, `test_sessions_from_detail`, `test_block_policy_and_restore` | sessão encerrada com duração; bloqueio → negado |
| RF-EXT-03 — configuração inválida nunca carregada | `radius_client._apply` (rollback) | `test_rejected_config_is_rolled_back_without_restart` | FreeRADIUS segue atendendo |
| RF-AUD-01 — toda alteração gera evento auditável | `audit.record` chamado em cada `*_client.py` | `test_admin_permissions` (checa `/api/audit`) | linha na aba Auditoria com `correlation_id` |

(Como no exemplo do próprio enunciado, esta tabela não representa testes reais contra os servidores
físicos — isso só acontece no roteiro de validação de `docs/instalacao.md`, checkpoint por vez.)

## 4. Incremento 3 — Laboratório virtual (implementado)

Arquitetura, estados, política de reserva, persistência, checkpoints de instalação (host Windows,
rede host-only, VRDE, imagem-base, agente e console), testes T-VDI e roteiro de medição estão em
[`docs/laboratorio-virtual.md`](laboratorio-virtual.md). Decisões: ADR-004 e ADR-006.

## 5. Incremento 4 — serviço exclusivo: Autenticação RADIUS (opção 5)

**Status:** escolhido pelo discente e **implementado**; a validação do Prof. Matias (seção 8.4) ainda
precisa ser registrada abaixo — se ele pedir mudança de escopo, o registro e o módulo serão
ajustados. Instalação, validação e experimento: [`docs/radius.md`](radius.md).

### 5.1 Registro (formato da seção 8.4)

| Campo | Conteúdo |
|---|---|
| Responsável | Yuri Carlos Alves |
| Categoria | 5 — Autenticação RADIUS (AAA: autenticação, autorização e contabilização) |
| Software | FreeRADIUS 3 no Debian (`freeradius`, `freeradius-utils`); no Ubuntu, `freeradius-utils` (radtest/radclient) e `libpam-radius-auth` |
| Problema | A empresa fictícia não tem ponto único de autenticação para equipamentos e serviços de rede (NAS): cada um mantém senhas próprias, não há revogação central nem registro de quem usou o quê e por quanto tempo. |
| Operações do console | Listar/criar/remover **clientes NAS** (IP + segredo compartilhado); listar/criar/bloquear/remover **usuários RADIUS** (senha guardada só como hash); associar usuário a **política** (grupo com `Session-Timeout` e bloqueio por horário/estado); consultar **autenticações aceitas/negadas** e **sessões contabilizadas** (início, fim, duração, bytes); validar a configuração antes de aplicar e restaurar a versão anterior. |
| Recursos necessários | Debian `192.168.100.10` (UDP 1812/1813, sem exposição fora da rede interna); Ubuntu `192.168.100.30` como NAS e cliente real; regras de sudoers específicas (sem curinga), no mesmo padrão de DNS/DHCP. |
| Testes | T-EXT-01: usuário criado pelo console faz login SSH no Ubuntu via `pam_radius_auth` → aceito; bloqueado pelo console → negado; sessão aparece na contabilização e na auditoria. T-EXT-02: falha controlada (segredo do NAS divergente) → pedidos descartados e diagnosticados no log → correção pelo console → reteste aceito. Desempenho: ver 5.3. |
| Validação do professor | *(pendente — preencher com data e observações)* |

### 5.2 Desenho (mesmo padrão de DNS/DHCP)

- `radius_client.py` + `routers/radius.py` + `pages/Radius.jsx`, SSH self-loopback e sudoers mínimo
  (ADR-001); leitura para `leitor+`, escrita só `admin`; auditoria em toda ação.
- Arquivos gerenciados inteiros pelo console em `/etc/freeradius/3.0/console-n2/` (estado JSON +
  `clients.conf` + `users` gerados), incluídos uma única vez pelo `deploy/freeradius/instalar.sh`,
  sem tocar no resto (ADR-002).
- Validar com `freeradius -XC` antes de reiniciar: como o FreeRADIUS só valida a árvore no lugar
  dela, o candidato é instalado e, se recusado, a versão anterior volta na mesma operação; só uma
  configuração aceita é versionada e carregada (ADR-003).
- Contabilização lida dos arquivos `detail` de `radacct`; aceitos/negados lidos do log com
  `auth = yes`. Segredos de NAS e hashes de senha nunca voltam para o navegador nem para a auditoria.

### 5.3 Hipótese de desempenho (seção 8.5)

**Hipótese:** o custo do esquema de hash de senha domina a latência de autenticação PAP sob carga:
com `Crypt-Password` (SHA-512, 5000 rodadas) a vazão máxima cai de forma mensurável em relação a
`SSHA2-256-Password`, enquanto o número de usuários no arquivo (100 vs. 5000) tem efeito menor.

**Carga controlada:** `radclient` a partir do Ubuntu, com número de pedidos e paralelismo fixos
(ex.: 1000 pedidos; 1, 10 e 50 em paralelo), repetido 3 vezes por cenário.
**Métricas:** pedidos/s, latência média e p95, perdas (sem resposta), CPU do `freeradius`.
**Comparação:** 2 esquemas de hash × 2 tamanhos de base. **Limites:** apontar o paralelismo em que
aparecem perdas ou timeouts e o que limita (CPU da VM, fila do servidor).
