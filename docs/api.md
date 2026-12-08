# Contrato da API do Console N2

Gerado a partir das rotas do backend (`backend/app/routers/`). Todas as rotas ficam sob `/api` e
respondem JSON. A documentação interativa do FastAPI fica em `/docs` quando o console está no ar.

## Autenticação e sessão

- `POST /api/auth/login` cria uma sessão e devolve o cookie `console_session` (`HttpOnly`, `SameSite=Lax` e `Secure` quando o console roda em HTTPS com `CONSOLE_COOKIE_SECURE=1`).
- A sessão expira em **1 h absoluta** (`CONSOLE_SESSION_TTL`) ou após **15 min sem requisições** (`CONSOLE_SESSION_IDLE`); o logout apaga a sessão no servidor.
- **5 falhas** de login seguidas para o mesmo usuário e IP em 15 min bloqueiam novas tentativas por **5 min** (HTTP 429), e o bloqueio é auditado.
- **CSRF:** todo método que altera estado exige o cabeçalho `X-Requested-With: console`, que um site de terceiros não consegue enviar.
- **Autorização** em cada requisição, pelo backend: `leitor < operador < admin`. Uma rota de escrita chamada por GET responde 403 antes de 405, para não revelar a rota.

## Erros

Erros de negócio vêm como `{"detail": {"code": "...", "message": "..."}}`, com mensagem sem detalhes internos.

| HTTP | `code` | Quando |
|---|---|---|
| 400 | `invalid_input` | Valor fora da lista permitida, nome/IP/MAC inválido, duplicidade |
| 401 | — | Sem sessão, sessão expirada ou credenciais inválidas |
| 403 | `forbidden` / — | Perfil insuficiente, recurso de outro usuário, CSRF |
| 404 | `not_found` | Registro, instância ou versão inexistente |
| 409 | `conflict` | Operação concorrente no mesmo recurso, cota excedida, nada a restaurar |
| 413 | `too_large` | Upload acima de `CONSOLE_MAX_UPLOAD_MB` (10 MB) |
| 429 | — | Excesso de tentativas de login |
| 422 | `dns_invalid_zone`, `dhcp_invalid_config` | O validador oficial (`named-checkzone`, `kea-dhcp4 -t`) recusou: a versão válida continua no ar |
| 502 | `service_error`, `dns_query_error`, FTP… | O serviço recusou ou falhou (ex.: `systemctl`, consulta DNS) |
| 503 | `dns_config`, `dhcp_config` | Configuração do console incompleta (variável do `.env` faltando) |
| 502 | `unknown_state` | Sem conexão SSH com o Debian: **estado desconhecido**, não "parado" |

## Timeouts e repetição

| Camada | Timeout | Comportamento |
|---|---|---|
| SSH até o Debian | 8 s de conexão | Falha vira 502 `unknown_state` ("estado desconhecido"); nada é reaplicado automaticamente |
| Verificação pós-ação (serviços) | 15 s | Se o systemd não chegar ao estado esperado, a ação é auditada como `falha` |
| Consulta DNS | 5 s | Timeout → 503 |
| Agente do laboratório | 30 s por chamada; clonagem 900 s | Em timeout, o provisionador consulta o host antes de repetir (sem clone duplicado) |
| Prontidão do desktop | 600 s | Passado o limite, a instância vai para `falha` e os recursos parciais são limpos |

Falhas do agente do laboratório não viram erro HTTP: o pedido já foi aceito, e a falha aparece no estado e no erro da tarefa (aba Laboratório), que o provisionador reconcilia.

**Repetição:** `POST /api/lab/instances` leva um `op_id` gerado pelo navegador, e repetir o mesmo `op_id` devolve a mesma instância. As ações de serviço têm trava por serviço: uma segunda ação concorrente recebe 409.

## Rotas

Perfil mínimo exigido. *Login* = qualquer usuário autenticado.

| Método | Rota | Perfil | Descrição |
|---|---|---|---|
| `POST` | `/api/auth/login` | público | Login; cria sessão (cookie HttpOnly). 401 credenciais inválidas; 429 após 5 falhas |
| `POST` | `/api/auth/logout` | login | Encerra e invalida a sessão no servidor |
| `GET` | `/api/auth/me` | login | Usuário e perfil da sessão |
| `GET` | `/api/metrics` | leitor | CPU, memória, disco, uptime (origem, unidade e horário da coleta) |
| `GET` | `/api/services` | leitor | Estado dos 8 serviços (systemd + porta TCP) |
| `GET` | `/api/http-latency` | leitor | Latência de uma requisição HTTP ao Apache (o que é medido vem na resposta) |
| `GET` | `/api/services/catalog` | leitor | Serviços controláveis, ações e consequência de parar cada um |
| `POST` | `/api/services/control` | operador | Iniciar/parar/reiniciar `{service, action}`; verifica no systemd depois. Operador+ (leitor: 403 auditado) |
| `GET` | `/api/files` | leitor | Lista arquivos do FTP |
| `POST` | `/api/files/upload` | operador | Envia por FTP e compara SHA-256 (original, FTP e site) |
| `GET` | `/api/files/download` | leitor | Baixa pelo FTP |
| `GET` | `/api/email/accounts` | leitor | Caixas de teste atribuídas |
| `GET` | `/api/email/messages` | leitor | Mensagens da caixa (IMAP) |
| `GET` | `/api/email/message` | leitor | Uma mensagem (IMAP) |
| `POST` | `/api/email/send` | operador | Envia por SMTP e salva em Enviados (IMAP) |
| `GET` | `/api/ssh/info` | leitor | Identificação do host por SSH (chave + host key conferida) |
| `POST` | `/api/ssh/hostname/change` | admin | Altera hostname (comando predefinido) |
| `POST` | `/api/ssh/hostname/restore` | admin | Restaura hostname original |
| `GET` | `/api/logs` | leitor | Últimas linhas do journal de um serviço da lista permitida |
| `GET` | `/api/dns/{zone}` | leitor | Registros da zona (`empresa.test` ou reversa) |
| `POST` | `/api/dns/record` | admin | Cria/altera registro; valida, versiona, `named-checkzone`, `rndc reload` |
| `POST` | `/api/dns/record/delete` | admin | Remove registro |
| `POST` | `/api/dns/{zone}/restore` | admin | Restaura a versão anterior da zona |
| `GET` | `/api/dns/query/run` | leitor | Consulta o BIND (NOERROR/NOANSWER/NXDOMAIN + tempo) |
| `GET` | `/api/dhcp/config` | leitor | Sub-rede, faixa, concessão e opções aplicadas |
| `GET` | `/api/dhcp/leases` | leitor | Concessões reais do Kea |
| `POST` | `/api/dhcp/reservation` | admin | Cria reserva MAC→IP; valida sub-rede, duplicidade e infraestrutura; `kea-dhcp4 -t` |
| `POST` | `/api/dhcp/reservation/delete` | admin | Remove reserva (não revoga a concessão ativa) |
| `POST` | `/api/dhcp/restore` | admin | Restaura a configuração anterior |
| `GET` | `/api/lab/catalog` | leitor | Imagens e perfis |
| `GET` | `/api/lab/capacity` | leitor | Capacidade do host: atribuído × medido |
| `GET` | `/api/lab/instances` | operador | GET: instâncias do usuário · POST: pede desktop `{image, profile, op_id}` (idempotente) |
| `POST` | `/api/lab/instances` | operador | GET: instâncias do usuário · POST: pede desktop `{image, profile, op_id}` (idempotente) |
| `GET` | `/api/lab/instances/{instance_id}` | operador | Detalhe e transições (dono; admin também vê, desliga e exclui, mas nunca recebe os dados de acesso) |
| `POST` | `/api/lab/instances/{instance_id}/start` | operador | Liga a instância |
| `POST` | `/api/lab/instances/{instance_id}/stop` | operador | Desliga (ACPI, força após timeout) |
| `POST` | `/api/lab/instances/{instance_id}/delete` | operador | Exclusão controlada (confere dono e UUID; nunca a base) |
| `GET` | `/api/lab/instances/{instance_id}/access` | operador | Dados RDP (host, porta, usuário, senha) só ao dono e só se disponível |
| `GET` | `/api/radius/config` | leitor | Clientes NAS, políticas e usuários (sem senhas) |
| `GET` | `/api/radius/events` | leitor | Autenticações recentes (aceita, negada, segredo incorreto, NAS desconhecido) |
| `GET` | `/api/radius/sessions` | leitor | Sessões da contabilização |
| `GET` | `/api/radius/client/{name}/secret` | admin | Mostra o segredo de um NAS (admin, auditado) |
| `POST` | `/api/radius/client` | admin | Cria/altera cliente NAS |
| `POST` | `/api/radius/client/delete` | admin | Remove cliente NAS |
| `POST` | `/api/radius/policy` | admin | Cria/altera política |
| `POST` | `/api/radius/policy/delete` | admin | Remove política |
| `POST` | `/api/radius/user` | admin | Cria usuário (senha só como hash) |
| `POST` | `/api/radius/user/update` | admin | Bloqueia, desbloqueia, troca política ou senha |
| `POST` | `/api/radius/user/delete` | admin | Remove usuário |
| `POST` | `/api/radius/load` | admin | Gera a base de carga do experimento |
| `POST` | `/api/radius/load/delete` | admin | Remove a base de carga |
| `POST` | `/api/radius/restore` | admin | Restaura a configuração anterior |
| `POST` | `/api/radius/test` | operador | Teste de autenticação a partir do Debian |
| `GET` | `/api/audit` | operador | Auditoria: admin vê tudo; operador só as próprias ações; leitor 403 |

## Camada remota

| Destino | Protocolo | Contrato |
|---|---|---|
| Debian (DNS, DHCP, RADIUS, serviços, logs) | SSH com chave, host key conferida (`known_hosts`) | Só comandos exatos de `deploy/sudoers/console-n2-servicos`, com argumentos separados |
| Agente do laboratório (Windows) | HTTP `192.168.56.10 → 192.168.56.1:8765`, token Bearer | Operações fixas em `/v1`: `health`, `inventory`, `instances` (clonar), `instances/by-op/{op_id}`, `configure`, `start`, consulta, `stop`, `delete`; origem restrita a `192.168.56.10`; valida UUID, nome, perfil e porta |
| FTP, SMTP, IMAP | ftplib, smtplib, imaplib | Credenciais só no `backend/.env` |
