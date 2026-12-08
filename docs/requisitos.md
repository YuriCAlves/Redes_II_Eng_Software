# Visão, requisitos e rastreabilidade

## 1. Visão

**Problema.** A empresa fictícia do laboratório mantém arquivos, correio e acesso remoto com
comandos manuais, e o conhecimento fica concentrado em poucas pessoas. Os erros de operação não
deixam rastro, e as mudanças não são reproduzíveis.

**Público-alvo.** Administradores e operadores da rede do laboratório. O cenário de aplicação é o
**IFCE campus Acopiara**: um servidor do campus forneceria DNS, DHCP, autenticação centralizada e
desktops padronizados sob demanda para laboratórios de informática, acessados por estações leves.

**Objetivos.**
1. Operar os serviços por um console único, com perfis de acesso e sem comandos livres.
2. Tornar toda alteração validada, versionada, reversível e auditada.
3. Acrescentar à base da N1 os quatro incrementos: DNS, DHCP, laboratório virtual e RADIUS.

**Escopo.** Console web (FastAPI + React) no Debian, controlando os serviços do próprio Debian por
SSH e o VirtualBox do host físico por um agente próprio. Cliente de teste: o Ubuntu.

**Restrições.**
- Um único host físico com 9,9 GiB de RAM.
- VirtualBox 7.2.16 no Windows.
- Rede sem TLS legado para FTP, SMTP e IMAP, isolada na rede interna.
- Sem exposição à internet.
- Trabalho individual.

**Funcionalidades existentes (N1, preservadas).** Login com perfis, métricas, FTP com SHA-256,
e-mail SMTP/IMAP com Enviados, SSH (identificação e hostname), logs e notificações.

**Incrementos finais (N2).** DNS (BIND 9), DHCP (Kea), laboratório virtual (VirtualBox + agente),
serviço exclusivo RADIUS (FreeRADIUS), controle de serviços com recuperação do SSH e auditoria
persistente.

## 2. Requisitos funcionais

Prioridade: **A** obrigatório pelo enunciado · **M** importante · **B** desejável.
Situação: ✅ atendido e testado · ⚠️ atendido com limitação · ❌ não atendido.

| ID | Requisito | Prioridade | Critério de aceitação | Situação |
|---|---|---|---|---|
| RF-BASE-01 | Login com perfis admin, operador e leitor | A | Credencial errada → 401 genérico; cada perfil vê só o permitido | ✅ |
| RF-BASE-02 | Métricas do servidor com origem, unidade, horário e marca de desatualizado | A | Coleta a cada 5 s; após 3 ciclos sem resposta, os cartões ficam esmaecidos | ✅ |
| RF-BASE-03 | FTP: upload, listagem, download e hash | A | SHA-256 igual no original, no FTP e no site | ✅ |
| RF-BASE-04 | E-mail: envio SMTP, leitura IMAP, cópia em Enviados | A | Mensagem enviada, recebida e consultada de novo após nova sessão | ✅ |
| RF-BASE-05 | SSH: identificação do host e alteração/restauração de hostname | A | Host key conferida; hostname restaurado ao original | ✅ |
| RF-SVC-01 | Iniciar, parar e reiniciar serviços permitidos | A | Confirmação com servidor, serviço e consequência; estado conferido no systemd depois | ✅ |
| RF-SVC-02 | Recuperar o canal SSH quando ele for parado pelo painel | A | Timer armado antes do `stop`; sshd volta em 120 s; painel mostra a indisponibilidade | ✅ |
| RF-DNS-01 | Criar, alterar e remover registros A, CNAME, MX e PTR | A | Ubuntu resolve o novo nome; evento na auditoria | ✅ |
| RF-DNS-02 | Recusar registro inválido e restaurar versão anterior | A | Valor inválido → 400/422 sem trocar a zona; restauração reaplica a versão válida | ✅ |
| RF-DNS-03 | Consultar o DNS pelo painel | M | Mostra NOERROR, NOANSWER ou NXDOMAIN, com servidor e tempo | ✅ |
| RF-DHCP-01 | Mostrar sub-rede, faixa, concessão e opções aplicadas | A | Valores iguais aos do `kea-dhcp4.conf` | ✅ |
| RF-DHCP-02 | Listar concessões reais | A | O Ubuntu aparece com MAC, IP e validade | ✅ |
| RF-DHCP-03 | Criar e remover reservas, recusando conflitos e IPs de infraestrutura | A | `.10` recusado e auditado como `falha`; reserva reconhecida na renovação | ✅ |
| RF-DHCP-04 | Restaurar a configuração anterior | A | Reserva anterior volta e o cliente recebe o IP anterior | ✅ |
| RF-VDI-01 | Catálogo com imagem Linux versionada e dois perfis | A | `BASE-LINUX-v1` (v1), perfis p1 e p2 compatíveis com o host | ✅ |
| RF-VDI-02 | Criar desktop a partir da base, com dono e perfil | A | Instância com UUID, nome e proprietário próprios, e recursos do perfil | ✅ |
| RF-VDI-03 | Reservar capacidade e aplicar cota, sem clones duplicados | A | Pedido além da cota → negado e auditado; mesmo `op_id` → mesma instância | ✅ |
| RF-VDI-04 | Acompanhar a tarefa e retomar após falha do agente ou do backend | A | Estados registrados; nenhum clone duplicado após reinício | ✅ (testes automatizados) |
| RF-VDI-05 | Desktop acessível pelo Ubuntu por RDP | A | Remmina abre o XFCE da instância | ⚠️ acesso comprovado; print do Remmina pendente |
| RF-VDI-06 | Acesso só do proprietário; exclusão preserva base e VMs existentes | A | Outro usuário recebe 403 auditado; base continua em `VBoxManage list vms` | ✅ (testes); exclusão comprovada em 08/12 |
| RF-VDI-07 | Indicadores do host e das instâncias (atribuído × medido) | A | Aba mostra cota, capacidade atribuída e consumo medido | ✅ |
| RF-EXT-01 | Gerenciar clientes NAS, políticas e usuários RADIUS | A | Usuário criado no painel faz login SSH no Ubuntu | ✅ |
| RF-EXT-02 | Autenticação aceita e negada, e contabilização | A | Bloqueio → negado; eventos e sessões na aba | ✅ |
| RF-EXT-03 | Diagnosticar falha controlada (segredo do NAS) e corrigir | A | "Segredo do NAS incorreto" → correção → aceito | ✅ |
| RF-EXT-04 | Experimento de desempenho com hipótese, carga e métricas | A | Tabela de vazão e latência por esquema de hash e paralelismo | ⚠️ base de carga e script prontos; execução pendente |
| RF-AUD-01 | Auditar login, logout, consultas sensíveis, recusas e alterações | A | Cada evento tem usuário, perfil, recurso, ação, resultado e correlação | ✅ |
| RF-AUD-02 | Auditoria global para admin e só as próprias ações para operador | A | Leitor recebe 403; operador vê só as dele | ✅ |

## 3. Requisitos não funcionais

| ID | Requisito | Prioridade | Critério de aceitação | Situação |
|---|---|---|---|---|
| RNF-SEG-01 | Senhas com hash adequado | A | Argon2id (console), SSHA2-256 (RADIUS) | ✅ |
| RNF-SEG-02 | Limitar tentativas de login | A | 5 falhas em 15 min → bloqueio de 5 min (429), auditado | ✅ |
| RNF-SEG-03 | Expiração absoluta e por inatividade; logout invalida a sessão | A | 1 h absoluta; 15 min sem requisições | ✅ |
| RNF-SEG-04 | HTTPS no painel e cookie seguro | A | Console em `https://`; cookie `Secure` + `HttpOnly` + `SameSite` | ⚠️ suportado (`deploy/tls/`); HTTP na demonstração se o certificado não for instalado |
| RNF-SEG-05 | CSRF | A | Escrita sem `X-Requested-With: console` → 403 | ✅ |
| RNF-SEG-06 | Privilégio mínimo: sem root e sem sudo irrestrito | A | Só comandos exatos no sudoers, sem curingas | ✅ |
| RNF-SEG-07 | Segredos fora do Git, do frontend e dos logs | A | `.env`, `agent.json` e chaves no `.gitignore`; auditoria sem senhas | ✅ |
| RNF-SEG-08 | Entradas mapeadas para listas permitidas; sem concatenação em shell | A | Testes de nomes, IPs, MACs e serviços inválidos | ✅ |
| RNF-OPS-01 | Toda configuração versionada, validada e restaurável | A | Validador oficial antes de aplicar; versão anterior guardada | ✅ |
| RNF-OPS-02 | Estado desconhecido ≠ parado | A | Sem SSH → "Estado desconhecido" | ✅ |
| RNF-OPS-03 | Interface por teclado, com estados em texto além da cor | M | Pílulas com texto; foco visível | ✅ |
| RNF-QLD-01 | Testes automatizados | M | 216 (backend) + 21 (agente) aprovados | ✅ |

## 4. Casos de uso

### UC-01 — Publicar um nome no DNS
- **Ator:** administrador.
- **Pré-condições:** BIND ativo; zona `empresa.test` preparada; sessão admin.
- **Fluxo principal:**
  1. Abre a aba DNS.
  2. Informa nome, tipo e valor.
  3. O console valida, guarda a versão, grava, roda `named-checkzone`, incrementa o serial e faz `rndc reload`.
  4. O Ubuntu resolve o nome.
- **Falha:** valor inválido ou zona recusada pelo validador → mensagem clara; a zona em uso não muda; evento `falha`.
- **Resultado:** registro ativo e auditado; restauração disponível.

### UC-02 — Reservar o IP de um cliente no DHCP
- **Ator:** administrador.
- **Pré-condições:** Kea ativo na `enp0s8`; cliente com DHCP pelo NetworkManager.
- **Fluxo principal:**
  1. Cria a reserva MAC → IP.
  2. O console valida a sub-rede, a duplicidade e se o IP é de infraestrutura, e roda `kea-dhcp4 -t`.
  3. Aplica e recarrega o Kea.
  4. O cliente renova e recebe o IP reservado.
- **Falha:** IP `.10` → recusado ("reservado à infraestrutura"), auditado como `falha`, configuração preservada.
- **Resultado:** reserva aplicada. A concessão ativa só muda quando o cliente renova.

### UC-03 — Pedir um desktop do laboratório
- **Ator:** operador ou admin.
- **Pré-condições:** agente no host; base `BASE-LINUX-v1` desligada; cota disponível.
- **Fluxo principal:**
  1. Escolhe imagem e perfil.
  2. O console confere a cota e reserva a capacidade em transação.
  3. O provisionador clona, configura, liga sem janela (headless) e espera o sinal de prontidão.
  4. Aparece **Disponível**.
  5. O dono vê os dados RDP e abre pelo Remmina.
- **Falha:** cota excedida → negado e auditado. Agente fora → a tarefa espera e retoma sem novo clone. Prontidão não alcançada em 600 s → `falha` e limpeza dos recursos parciais.
- **Resultado:** desktop próprio, com hostname e MAC únicos.

### UC-04 — Autenticar um login pelo RADIUS
- **Ator:** usuário final (no Ubuntu) e administrador (no console).
- **Pré-condições:** NAS `ubuntu` cadastrado com segredo; usuário com política.
- **Fluxo principal:**
  1. `ssh maria@192.168.100.30`.
  2. O Ubuntu envia um Access-Request.
  3. O FreeRADIUS confere o NAS, a senha e a política e responde Accept.
  4. A sessão é contabilizada.
- **Falha:** usuário bloqueado → Reject. Segredo divergente → "Segredo do NAS incorreto"; o administrador corrige e testa de novo.
- **Resultado:** acesso concedido ou negado conforme a política, com evento na aba RADIUS.

### UC-05 — Consultar a trilha de auditoria
- **Ator:** admin (global) ou operador (só as próprias ações).
- **Pré-condições:** sessão válida.
- **Fluxo principal:** abre Auditoria, filtra por recurso e vê usuário, ação, resultado e horário.
- **Falha:** o leitor recebe 403, e a tentativa também é registrada.
- **Resultado:** histórico preservado entre sessões.

### UC-06 — Recuperar o controle depois de parar o SSH
- **Ator:** operador ou admin.
- **Pré-condições:** sudoers instalado.
- **Fluxo principal:**
  1. Confirma "Parar ssh".
  2. O console arma o timer de 120 s e para o ssh.
  3. A aba avisa e bloqueia as ações.
  4. O sshd volta sozinho e as ações são liberadas.
- **Falha:** o timer não arma → o ssh não é parado (409). Contingência: console da VM, `sudo systemctl start ssh`.
- **Resultado:** controle retomado sem intervenção manual (comprovado em 08/12/2026).

## 5. Rastreabilidade

Versão: tag **`entrega-final-n2`**. Testes automatizados em `backend/tests/` e `labagent/tests/`;
evidências em [`../evidencias/`](../evidencias/) e na tabela de [`testes.md`](testes.md).

| Requisito | Componente | Teste automatizado | Teste funcional → evidência |
|---|---|---|---|
| RF-DNS-01 | `dns_client.create_record`, `routers/dns.py` | `test_create_record_applies_and_versions` | T-DNS-01 → `T-DNS-01.png`, `T-DNS-01-ubuntu.png` |
| RF-DNS-02 | `dns_client` (validação, `_apply`, `restore`) | `test_invalid_names`, `test_create_record_invalid_zone_is_rejected_by_checkzone`, `test_restore_reapplies_previous_version` | T-DNS-02 (NXDOMAIN, recusa, restauração) |
| RF-DHCP-02/03 | `dhcp_client.create_reservation`, `leases` | `test_create_reservation_applies_and_versions`, `test_ip_must_be_in_subnet_and_not_infra` | T-DHCP-01..03 → `T-DHCP-01.png`, `T-DHCP-02*.png`, `T-DHCP-03.png` |
| RF-SVC-01/02 | `service_control.py`, `routers/services.py`, sudoers | `test_stop_verifies_and_audits`, `test_stopping_ssh_arms_recovery_first`, `test_ssh_not_stopped_without_recovery` | T-SVC-01/02 → Auditoria de 08/12 |
| RF-VDI-02/03 | `lab.request_instance` (transação, `op_id`), agente `clone` | `test_full_flow_until_ready_and_access`, `test_concurrent_requests_never_exceed_capacity`, `test_concurrent_duplicate_op_creates_one`, `test_quota_per_user` | T-VDI-01/02 → `T-VDI-01.png`, Auditoria `lab.request negado` |
| RF-VDI-04 | `_Step.run`, reconciliação | `test_clone_timeout_checks_host_before_retrying`, `test_agent_down_then_back`, `test_backend_restart_reconciles` | T-VDI-03 (automatizado) |
| RF-VDI-06 | `lab.authorize`, agente `managed_info` | `test_other_user_cannot_see_or_access`, `test_never_touches_base_or_unmanaged_vms` | T-VDI-04 → Auditoria `lab.excluida` |
| RF-EXT-01/02 | `radius_client`, FreeRADIUS, `pam_radius_auth` | `test_create_client_and_user_applies_and_versions`, `test_parse_auth_log`, `test_sessions_from_detail`, `test_block_policy_and_restore` | T-EXT-01/01b → `T-EXT-01.png`, `T-EXT-01b*.png` |
| RF-EXT-03 | `radius_client._apply` (rollback), eventos | `test_rejected_config_is_rolled_back_without_restart` | T-EXT-02 → `T-EXT-02.png` |
| RF-AUD-01/02 | `audit.record`, `routers/audit.py` | `test_admin_permissions`, `test_refused_dhcp_and_dns_changes_are_audited`, `test_service_control_roles_and_denial_is_audited` | T-AUD-01 → aba Auditoria |
| RNF-SEG-02/03 | `security.py`, `routers/auth.py` | `test_login_is_blocked_after_repeated_failures`, `test_session_expires_after_inactivity` | — |

## 6. Pendências e limitações

- **Experimento RADIUS (RF-EXT-04):** a base de carga (1000 usuários) e `scripts/radius_carga.py`
  estão prontos; os números entram em [`radius.md`](radius.md) quando o experimento for executado.
- **HTTPS (RNF-SEG-04):** suportado com certificado autoassinado (`deploy/tls/gerar-certificado.sh`).
  Sem ele, o console roda em HTTP só na rede interna e na host-only, nunca exposto à internet. O
  agente do laboratório fala HTTP + token na host-only, e o RDP é VRDE sem TLS, restrito à host-only.
- **Validação do RADIUS pelo professor:** o registro está em [`plano-extensoes.md`](plano-extensoes.md), seção 5.1.
- **Laboratório:** um host só, com **1 sessão simultânea testada** (cota de 2 instâncias). Não
  comprova alta disponibilidade nem capacidade para uma turma.
- **T-VDI-03** (interromper o agente no meio da tarefa) foi verificado por testes automatizados,
  não ao vivo.
