# Modelo de dados

O console guarda os **dados da aplicação** num SQLite local (`CONSOLE_DB_PATH`, padrão
`backend/console.db`). As **concessões DHCP** e as **configurações dos servidores** não ficam nesse
banco: elas continuam nos arquivos e bancos de cada serviço, e o console só as lê e versiona.

| Tipo de dado | Onde fica | Quem é a fonte da verdade |
|---|---|---|
| Usuários, sessões, auditoria, tarefas do laboratório | SQLite do console | O console |
| Cópias versionadas de configuração (zona DNS, `kea-dhcp4.conf`, estado do RADIUS) | SQLite do console (`config_versions`) | O arquivo no servidor; a cópia serve para restaurar |
| Concessões DHCP (leases) | `/var/lib/kea/kea-leases4.csv` no Debian | O Kea: o console só lê e nunca grava |
| Zona DNS, `kea-dhcp4.conf`, `clients.conf` e `users` do FreeRADIUS | `/etc/bind`, `/etc/kea`, `/etc/freeradius/3.0/console-n2/` | Os próprios serviços |
| Eventos e sessões RADIUS | `/var/log/freeradius/` (log e `radacct`) | O FreeRADIUS: o console só lê |
| Estado das VMs do laboratório | VirtualBox no host (marcas em `extradata`) | O hipervisor; o banco é reconciliado com ele |

## Entidades e relações

```mermaid
erDiagram
  users ||--o{ sessions : "abre"
  users ||--o{ audit_log : "username"
  users ||--o{ lab_instances : "owner"
  lab_instances ||--o{ lab_transitions : "registra"
  lab_instances ||--o{ audit_log : "correlation_id"

  users {
    int id PK
    text username UK
    text password_hash "Argon2id"
    text role "leitor | operador | admin"
    int active
  }
  sessions {
    text token_hash PK "SHA-256 do token; o token nunca é gravado"
    int user_id FK
    int expires_at "expiração absoluta"
    int last_seen "expiração por inatividade"
  }
  audit_log {
    int id PK
    text ts "UTC"
    text username
    text role
    text resource "dns, dhcp, lab, radius, services, auth..."
    text action
    text result "ok | falha | negado"
    text correlation_id
    text detail "sanitizado"
  }
  config_versions {
    int id PK
    text module "dns | dhcp | radius"
    text username
    text content "arquivo completo anterior"
  }
  lab_instances {
    int id PK
    text op_id UK "idempotência"
    text correlation_id
    text owner
    text name UK
    text image_id
    text image_version
    text profile_id
    int cpus
    int memory_mb
    text state
    text vbox_uuid
    text mac
    text ip
    int vrde_port "única entre instâncias ativas"
    real measured_cpu
    real measured_ram_mb
  }
  lab_transitions {
    int id PK
    int instance_id FK
    text from_state
    text to_state
    text detail
  }
  kv {
    text key PK
    text value "ex.: hostname original, último serial DNS"
  }
```

## Regras importantes

- **Senhas e tokens:** só hashes. Senhas do console em Argon2id, senhas do RADIUS em SSHA2-256 (ou
  SHA-512 crypt na base de carga) e tokens de sessão em SHA-256. A senha RDP de cada desktop fica no banco
  só enquanto a instância existe, aparece apenas para o dono e é apagada na exclusão. Ao agente vai
  só o SHA-256 dela.
- **Auditoria só cresce:** a aplicação só faz `INSERT` em `audit_log` e não oferece edição nem
  exclusão pelo painel. Isso **não** torna o registro inviolável para quem administra o banco ou o
  Debian (seção 7.3).
- **Estados do laboratório:** `solicitada → em_criacao → iniciando → disponivel ⇄ desligada`, mais
  `falha`, `em_exclusao` e `excluida`. Cada mudança vira uma linha em `lab_transitions`.

## Migrações

O esquema é criado por `init_db()` na partida do backend (`CREATE TABLE IF NOT EXISTS`).
Colunas novas entram com `ALTER TABLE` idempotente no mesmo ponto. Exemplo: `sessions.last_seen`,
adicionada em dezembro de 2026, é criada sozinha em bancos antigos (há teste para isso). Não há
migração que apague dados.

**Voltar para uma versão anterior:** as colunas novas são opcionais (têm `DEFAULT`), então uma
versão antiga do código continua lendo o banco novo. Mesmo assim, antes de atualizar, guarde uma
cópia do banco (veja [`operacao.md`](operacao.md)).

## Retenção

| Dado | Retenção |
|---|---|
| `audit_log` | Indefinida, sem expurgo automático (projeto acadêmico, volume pequeno). Para arquivar: copiar o banco e apagar linhas antigas direto no SQLite, fora do painel |
| `config_versions` | Indefinida. A restauração usa a versão mais recente |
| `sessions` | Removidas no logout, na expiração ou no próximo login de qualquer usuário |
| `lab_instances` | A linha fica como histórico (`excluida`, sem senha); o disco da VM é apagado na exclusão |
| Leases do Kea e logs do FreeRADIUS | Política dos próprios serviços (Kea faz limpeza; logrotate do Debian) |
