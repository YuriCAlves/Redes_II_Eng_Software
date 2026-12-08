# Console N2 — Administração de Serviços de Rede

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![Debian](https://img.shields.io/badge/Debian-12-A81D33?logo=debian&logoColor=white)
![Testes](https://img.shields.io/badge/testes-234%20aprovados-2ea44f)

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

**Laboratório virtual:** o agente roda no host Windows (`labagent/`, `run_agent.ps1`). A imagem-base,
a rede host-only e o agente estão em [`docs/laboratorio-virtual.md`](docs/laboratorio-virtual.md).

## Testes

```bash
cd backend && pytest -q       # 213 testes: auth, perfis, DNS, DHCP, RADIUS, lab, serviços, sudoers, auditoria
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
- **Senhas:** Argon2id no console; SSHA2-256 no RADIUS; nada em texto claro.
- **Segredos fora do Git:** `.env`, `agent.json` e chaves estão no `.gitignore`.
- **Laboratório:** o agente aceita só o Debian (`192.168.56.10`), com token Bearer, e impõe cotas.
- **Auditoria:** toda ação, inclusive as recusadas, é registrada com usuário, alvo e resultado.

## Estrutura do repositório

```
├── backend/          FastAPI: app/ (routers, clientes de DNS, DHCP, RADIUS, lab, serviços), tests/
├── frontend/         React + Vite (src/) e o build pronto (dist/) servido pelo backend
├── labagent/         Agente do laboratório no host Windows e arquivos da imagem-base (guest/)
├── deploy/           sudoers, modelo do Kea e instalação do FreeRADIUS
├── scripts/          registro da host key, medição do laboratório, carga do RADIUS
├── docs/             rede, arquitetura, instalação, testes, decisões, roteiro da apresentação
└── evidencias/       prints dos testes funcionais
```

## Documentação

| Documento | Conteúdo |
|---|---|
| [`docs/rede.md`](docs/rede.md) | **Rede detalhada:** topologia, endereçamento, portas, fluxos e problemas reais |
| [`docs/arquitetura.md`](docs/arquitetura.md) | Componentes do console e como se comunicam |
| [`docs/instalacao.md`](docs/instalacao.md) | Instalação, configuração, perfis, operação e solução de problemas |
| [`docs/plano-extensoes.md`](docs/plano-extensoes.md) | Decisões de arquitetura (ADRs), rastreabilidade e registro do serviço exclusivo |
| [`docs/radius.md`](docs/radius.md) | RADIUS: instalação, cliente NAS, políticas e testes |
| [`docs/laboratorio-virtual.md`](docs/laboratorio-virtual.md) | Laboratório: host Windows, imagem-base, agente e testes |
| [`docs/testes.md`](docs/testes.md) | Testes funcionais e automatizados, com links para as evidências |
| [`docs/ficha_verificacao.md`](docs/ficha_verificacao.md) | Ficha de verificação da N1 |
| [`docs/roteiro-apresentacao.md`](docs/roteiro-apresentacao.md) | Roteiro da demonstração (até 10 minutos) |

## Autor

**Yuri Carlos Alves** — Engenharia de Software, IFCE campus Acopiara
Professor: Matias Romario Pinheiro dos Santos · Redes II · 2026
