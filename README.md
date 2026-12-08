# Console N2 — Administração de Serviços de Rede

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![Debian](https://img.shields.io/badge/Debian-12-A81D33?logo=debian&logoColor=white)
![Testes](https://img.shields.io/badge/testes-237%20aprovados-2ea44f)

Projeto final (N2) da disciplina **Redes II** — Bacharelado em Engenharia de Software, IFCE campus
Acopiara.

Console web que roda **no próprio servidor Debian** (`192.168.100.10`) e administra, por uma
interface só, os serviços de rede do laboratório: monitoramento, controle de serviços, FTP, e-mail,
SSH e logs (N1) e, na N2, **DNS (BIND 9), DHCP (Kea), laboratório virtual sob demanda (VirtualBox)
e autenticação RADIUS (FreeRADIUS)**. Toda alteração é validada antes de ser aplicada e fica
registrada na auditoria.

---

## Sumário

- [Evolução](#evolução)
- [Funcionalidades](#funcionalidades)
- [Rede do laboratório](#rede-do-laboratório)
- [Tecnologias](#tecnologias)
- [Como rodar](#como-rodar)
- [Testes](#testes)
- [Segurança](#segurança)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Documentação](#documentação)
- [Versão e limitações](#versão-e-limitações)
- [Autor](#autor)

## Evolução

| Etapa | O que entrou |
|---|---|
| **N1** | Console web no Debian: login com 3 perfis, métricas em tempo real, FTP, e-mail, SSH e logs |
| **N2 · Incremento 1** | **DNS** interno `empresa.test` (BIND 9): registros A, CNAME, MX e PTR, validação e restauração |
| **N2 · Incremento 2** | **DHCP** (Kea): o Ubuntu sai do IP fixo; reservas por MAC; gateway, DNS e domínio anunciados |
| **N2 · Incremento 3** | **Laboratório virtual**: desktops Linux clonados sob demanda no VirtualBox, acesso por RDP |
| **N2 · Incremento 4** | **RADIUS** (serviço exclusivo): login SSH do Ubuntu autenticado, autorizado e contabilizado (AAA) |
| **N2 · Transversal** | Controle de serviços (iniciar, parar, reiniciar), auditoria `ok`/`falha`/`negado`, novo visual |

## Funcionalidades

| Aba | O que faz |
|---|---|
| **Visão Geral** | CPU, memória, disco, uptime e latência HTTP, com gráfico dos últimos 15 minutos |
| **Serviços** | Estado de 8 serviços; iniciar, parar e reiniciar com confirmação, verificação no systemd e auditoria. Parar o SSH arma antes uma recuperação automática |
| **Logs** | Últimas linhas do journal de cada serviço |
| **Auditoria** | Quem fez o quê, quando e com que resultado (`ok`, `falha`, `negado`) |
| **Arquivos · E-mail · SSH** | FTP com SHA-256, envio e leitura de e-mail, hostname por SSH (N1) |
| **DNS** | Registros da zona `empresa.test` e da reversa; valida com `named-checkzone` antes do `rndc reload` |
| **DHCP** | Reservas por MAC e concessões ativas; valida com `kea-dhcp4 -t`; recusa IPs da infraestrutura |
| **Laboratório** | Pede um desktop (perfil `p1` ou `p2`); cotas de vCPU, RAM e instâncias; acesso RDP com senha por instância |
| **RADIUS** | Clientes NAS, políticas (`padrao`, `visitante`, `suspenso`), usuários, eventos e sessões |

Perfis: **leitor** só consulta · **operador** altera serviços e configurações · **admin** tudo, inclusive usuários.

## Rede do laboratório

```mermaid
flowchart LR
  subgraph INT["Rede interna 192.168.100.0/24 · serviços"]
    DEB["Debian 12 · servidor<br/>.10 · Console :8000<br/>BIND :53 · Kea :67<br/>FreeRADIUS :1812/1813"]
    UBU["Ubuntu · cliente<br/>.30 (DHCP, reserva)"]
    LAB["Desktops do lab<br/>.100–.150 (Kea)"]
  end
  subgraph HO["Host-only 192.168.56.0/24"]
    WIN["Host Windows .56.1<br/>Agente :8765 · RDP :5001–5010"]
  end
  NET(("Internet"))
  UBU -- "DNS · DHCP · RADIUS · HTTP" --> DEB
  LAB -- "DHCP · DNS" --> DEB
  DEB -- "HTTP + token<br/>(.56.10 → .56.1)" --> WIN
  UBU -- "RDP (Remmina)" --> WIN
  WIN -. "clona e liga" .-> LAB
  DEB -- "NAT (enp0s3)" --> NET
```

O Debian é o **gateway** dos clientes (o Ubuntu não tem placa NAT). Endereçamento, portas, o
caminho de cada protocolo (DORA do DHCP, Access-Request do RADIUS etc.) e os problemas reais que
apareceram estão em **[`docs/rede.md`](docs/rede.md)**.

## Tecnologias

| Camada | Tecnologias |
|---|---|
| **Backend** | Python 3.11, FastAPI, Uvicorn, SQLite, Argon2id, Paramiko (SSH) |
| **Frontend** | React 18, Vite, React Router, Chart.js — sem dependências externas em tempo de execução |
| **Serviços de rede** | BIND 9, Kea DHCPv4, FreeRADIUS 3 (+ `pam_radius_auth` no Ubuntu), OpenSSH, Apache, vsftpd, Postfix, Dovecot |
| **Virtualização** | VirtualBox 7.2, VBoxManage, clones ligados, VRDE (RDP); agente próprio em FastAPI no host |
| **Testes** | pytest com servidores simulados |

## Como rodar

Resumo para quem já tem o Debian preparado. O passo a passo completo (pacotes, `.env`, sudoers,
zonas, Kea, FreeRADIUS, usuários) está em **[`docs/instalacao.md`](docs/instalacao.md)**.

```bash
# 1. Frontend (uma vez, precisa de internet)
cd frontend && npm install && npm run build && cd ..

# 2. Backend
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # ajuste os valores; segredos nunca vão para o Git
python create_user.py admin1 admin

# 3. Executar
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Acesse `http://192.168.100.10:8000` pelo Ubuntu, ou `http://192.168.56.10:8000` pelo Windows.
Para **HTTPS**, gere o certificado com `deploy/tls/gerar-certificado.sh` e suba o Uvicorn com
`--ssl-keyfile`/`--ssl-certfile` (veja [`docs/operacao.md`](docs/operacao.md)).

**Laboratório virtual:** o agente roda no host Windows (`labagent/`, `run_agent.ps1`). A imagem-base,
a rede host-only e o agente estão em [`docs/laboratorio-virtual.md`](docs/laboratorio-virtual.md).

## Testes

```bash
cd backend && pytest -q       # 216 testes: auth, sessão, perfis, DNS, DHCP, RADIUS, lab, serviços, sudoers, auditoria
cd labagent && pytest -q      # 21 testes: token, origens permitidas, cotas, comandos VBoxManage
```

Os testes funcionais nas VMs, com os resultados e os prints, estão em
[`docs/testes.md`](docs/testes.md) e [`evidencias/`](evidencias/).

## Segurança

- **Comandos exatos:** o console chega ao Debian por SSH e só executa os comandos listados em
  [`deploy/sudoers/console-n2-servicos`](deploy/sudoers/console-n2-servicos), sem curingas; serviço e
  ação vêm de listas fechadas, nunca do texto do usuário.
- **Validar → versionar → aplicar:** zona DNS, configuração do Kea e do FreeRADIUS são validadas
  antes de aplicar, com versão anterior guardada para restauração.
- **Senhas e sessão:** Argon2id no console; SSHA2-256 no RADIUS. Login bloqueado após 5 falhas; sessão
  expira em 1 h ou após 15 min sem uso; cookie `HttpOnly`/`SameSite` (e `Secure` em HTTPS); proteção CSRF.
- **Segredos fora do Git:** `.env`, `agent.json` e chaves estão no `.gitignore`.
- **Laboratório:** o agente aceita só o Debian (`192.168.56.10`), com token Bearer, e impõe cotas.
- **Auditoria:** toda ação, inclusive as recusadas, é registrada com usuário, alvo e resultado.

## Estrutura do repositório

```
├── backend/          FastAPI: app/ (routers, clientes de DNS, DHCP, RADIUS, lab, serviços), tests/
├── frontend/         React + Vite (src/) e o build pronto (dist/) servido pelo backend
├── labagent/         Agente do laboratório no host Windows e arquivos da imagem-base (guest/)
├── deploy/           sudoers, Kea, FreeRADIUS, certificado HTTPS e unidade systemd
├── scripts/          registro da host key, medição do laboratório, carga do RADIUS
├── docs/             requisitos, infraestrutura, rede, arquitetura, API, dados, ADRs, operação, testes
└── evidencias/       prints dos testes funcionais
```

## Documentação

| Documento | Conteúdo (seção do enunciado) |
|---|---|
| [`docs/requisitos.md`](docs/requisitos.md) | Visão, requisitos funcionais e não funcionais, casos de uso, rastreabilidade, pendências (9.1) |
| [`docs/infraestrutura.md`](docs/infraestrutura.md) | VMs, adaptadores, MACs, endereçamento, mudanças desde a N1, migração para DHCP e reversão (9.2) |
| [`docs/rede.md`](docs/rede.md) | **Rede detalhada:** topologia, portas, fluxos de DNS, DHCP, RADIUS e laboratório, problemas reais (9.2) |
| [`docs/arquitetura.md`](docs/arquitetura.md) | Componentes do console e como se comunicam (9.3) |
| [`docs/api.md`](docs/api.md) | Contrato da API: rotas, perfis, erros, timeouts, repetição, camada remota (9.3) |
| [`docs/dados.md`](docs/dados.md) | Modelo de dados, migrações e retenção (9.3) |
| [`docs/adr/`](docs/adr/README.md) | Decisões de arquitetura ADR-001 a ADR-007 (9.3) |
| [`docs/instalacao.md`](docs/instalacao.md) | Instalação e configuração dos serviços, perfis, sudoers, solução de problemas (9.4) |
| [`docs/laboratorio-virtual.md`](docs/laboratorio-virtual.md) | Laboratório: host, imagem-base, agente, estados, persistência (8.3, 9.4) |
| [`docs/radius.md`](docs/radius.md) | RADIUS: instalação, NAS, políticas, experimento de desempenho (8.4, 8.5) |
| [`docs/plano-extensoes.md`](docs/plano-extensoes.md) | Registro do serviço exclusivo e desenho dos incrementos (8.4) |
| [`docs/testes.md`](docs/testes.md) | Plano e resultados dos testes, com evidências (9.5, 11) |
| [`docs/operacao.md`](docs/operacao.md) | Implantação a partir de clone limpo, atualização, backup, volta de versão, manual operacional (9.5) |
| [`docs/roteiro-apresentacao.md`](docs/roteiro-apresentacao.md) | Roteiro da demonstração (até 10 minutos) (13) |
| [`docs/ficha_verificacao.md`](docs/ficha_verificacao.md) | Ficha de verificação da N1 |

## Versão e limitações

**Versão avaliada:** tag `entrega-final-n2` (o commit aparece em *Lançamentos*).

**Concluído:** base da N1 preservada; DNS, DHCP, laboratório virtual, RADIUS, controle de serviços
com recuperação do SSH e auditoria. Tudo testado nas VMs reais (evidências em [`evidencias/`](evidencias/)).

**Limitações conhecidas:**
- O experimento de desempenho do RADIUS tem a base de carga e o script prontos, mas os resultados
  ainda não estão em [`docs/radius.md`](docs/radius.md).
- HTTPS é suportado com certificado autoassinado. Sem o certificado instalado, o console roda em HTTP,
  só na rede interna e na host-only. O agente (HTTP + token) e o RDP (VRDE) ficam restritos à host-only.
- O laboratório roda num único host (9,9 GiB), com 1 sessão simultânea testada. Não comprova alta
  disponibilidade nem capacidade para uma turma.
- A interrupção do agente no meio de uma tarefa (T-VDI-03) foi coberta por testes automatizados, não ao vivo.

## Autor

**Yuri Carlos Alves** — Engenharia de Software, IFCE campus Acopiara
Professor: Matias Romario Pinheiro dos Santos · Redes II · 2026
