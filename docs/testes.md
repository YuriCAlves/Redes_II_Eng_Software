# Testes e evidências — Parte 2

Cada teste tem um print em [`evidencias/`](../evidencias/) com o nome do ID. Situação: ✅ aprovado ·
⏳ a registrar. Todos executados em 02/12 e 08/12/2026. Os testes automatizados rodam com `cd backend && pytest -q` (216 testes) e
`cd labagent && pytest -q` (21 testes).

## Testes funcionais (nas VMs)

| ID | Serviço | Passos | Resultado esperado | Situação | Evidência |
|---|---|---|---|---|---|
| T-BASE-01 | Servidor | Debian: `ip -4 -br addr` e `systemctl is-active bind9 kea-dhcp4-server freeradius ssh` | `.100.10` e `.56.10` ativos; 4× `active` | ✅ | [`T-BASE-01-debian.png`](../evidencias/T-BASE-01-debian.png) |
| T-DNS-01 | DNS | Console → DNS → criar A `demo` → `192.168.100.10`; no Ubuntu `dig demo.empresa.test +short` | Registro na lista; Ubuntu resolve `192.168.100.10`; auditoria `ok` | ✅ | [`T-DNS-01.png`](../evidencias/T-DNS-01.png), [`T-DNS-01-ubuntu.png`](../evidencias/T-DNS-01-ubuntu.png) |
| T-DNS-02 | DNS | Ubuntu: `dig @192.168.100.10 inexistente.empresa.test A`; console: criar A com valor inválido; remover `demo` e **Restaurar versão anterior** | `status: NXDOMAIN`; valor inválido recusado sem trocar a zona; `demo` volta | ⏳ | `T-DNS-02.png` |
| T-DHCP-01 | DHCP | Ubuntu: `ip -4 addr show enp0s3 && ip route` | IP `192.168.100.30`, gateway `192.168.100.10` | ✅ | [`T-DHCP-01.png`](../evidencias/T-DHCP-01.png) |
| T-DHCP-02 | DHCP | Console → DHCP: reserva `.30`; tentar reservar `.10` | Reserva ativa; `.10` recusado e auditado como `falha` | ✅ | [`T-DHCP-02.png`](../evidencias/T-DHCP-02.png), [`T-DHCP-02-recusa.png`](../evidencias/T-DHCP-02-recusa.png) |
| T-DHCP-03 | DHCP | Console troca a reserva do Ubuntu de `.30` para `.31`; Ubuntu renova | Ubuntu recebe `192.168.100.31`; restaurar volta ao `.30` | ✅ | [`T-DHCP-03.png`](../evidencias/T-DHCP-03.png) |
| T-EXT-01 | RADIUS | Ubuntu: `ssh maria@192.168.100.30` | Login aceito; evento **Aceita** na aba RADIUS | ✅ | [`T-EXT-01.png`](../evidencias/T-EXT-01.png) |
| T-EXT-01b | RADIUS | Bloquear `italo` no console; `ssh italo@192.168.100.30` com a senha certa | Recusado (`Permission denied`); desbloqueado → aceito | ✅ | [`T-EXT-01b.png`](../evidencias/T-EXT-01b.png), [`T-EXT-01b-console.png`](../evidencias/T-EXT-01b-console.png) |
| T-EXT-02 | RADIUS | Segredo errado em `/etc/pam_radius_auth.conf` | "Segredo do NAS incorreto"; corrigido → aceito | ✅ | [`T-EXT-02.png`](../evidencias/T-EXT-02.png) (contagem "Segredo do NAS incorreto: 2") |
| T-VDI-01 | Laboratório | Console → Laboratório → perfil `p1` | Estado **Disponível**; desktop abre por RDP | ✅ | [`T-VDI-01.png`](../evidencias/T-VDI-01.png) (VM `LAB-admin1-d38f1253` em execução; cota 1 de 2) |
| T-VDI-01b | Laboratório | No desktop: `hostnamectl && ip -br addr` | Hostname `lab-…` e IP do pool `.100–.150` | ✅ | Auditoria: `lab.access ok` |
| T-VDI-02 | Laboratório | Pedir uma instância além da cota | Recusado; auditoria `negado` | ✅ | Auditoria: `lab.request negado` (08/12) |
| T-VDI-04 | Laboratório | Excluir a instância | Estados `em_exclusao` → `excluida`; a VM some do VirtualBox | ✅ | Auditoria: `lab.em_exclusao` → `lab.excluida` (08/12) |
| T-SVC-01 | Serviços | Console → Serviços → parar e iniciar `bind9` | Confirmação; `ativo → inativo → ativo`; auditoria `ok` | ✅ | Auditoria: `service.stop`/`service.start ok` (08/12) |
| T-SVC-02 | Serviços | Parar o `ssh` pelo console | Ações bloqueadas com aviso; o sshd volta sozinho em 120 s (recuperação automática) | ✅ | Auditoria: `ssh (parar) … recuperação automática em 120s` (08/12 16:56) |
| T-DEP-01 | Implantação | Clonar o GitHub num diretório limpo, criar venv, instalar dependências e rodar os testes | Dependências instaladas; 216 + 21 testes aprovados | ✅ | [`T-DEP-clone-limpo.txt`](../evidencias/T-DEP-clone-limpo.txt) |
| T-SEG-01 | Segurança | Leitor tenta parar serviço, criar registro DNS ou ver auditoria | 403; tentativa registrada como `negado` | ✅ (automatizado: `test_service_control_roles_and_denial_is_audited`, `test_admin_permissions`) | — |
| T-AUD-01 | Auditoria | Console → Auditoria | Ações de DNS, DHCP, RADIUS, Lab e Serviços com `ok`/`falha`/`negado` | ✅ | Aba Auditoria (registros de 02/12 e 08/12) |

## Testes automatizados

| Conjunto | O que cobre | Resultado |
|---|---|---|
| `backend/tests` | Login, sessão (bloqueio por tentativas e inatividade) e perfis, DNS, DHCP, RADIUS, laboratório, controle de serviços, sudoers exatos, auditoria | 216 aprovados |
| `labagent/tests` | Agente do laboratório: token, origens permitidas, cotas, comandos VBoxManage | 21 aprovados |

## Problemas encontrados durante os testes

Os problemas reais de rede (perfil do NetworkManager, gateway do Kea, lease antigo, firewall do
Norton, segredo do NAS) e como foram resolvidos estão em [`rede.md`](rede.md#5-problemas-reais-de-rede-que-apareceram-e-como-foram-resolvidos).
