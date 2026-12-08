# Rede do laboratório — topologia, endereçamento, protocolos e fluxos

Este documento descreve a parte de redes do Console N2 como ela está rodando de verdade: as três
VMs, as três redes do VirtualBox, os endereços, as portas e o caminho de cada pacote nos quatro
incrementos da Parte 2 (DNS, DHCP, laboratório virtual e RADIUS).

## 1. Topologia

```mermaid
flowchart LR
  subgraph HOST["Host físico Windows · VirtualBox 7.2"]
    AG["Agente do laboratório<br/>FastAPI · 192.168.56.1:8765<br/>VBoxManage"]
    VRDE["VRDE (RDP) dos desktops<br/>192.168.56.1:5001-5010"]
  end

  subgraph HO["Rede host-only 192.168.56.0/24 · sem DHCP"]
  end

  subgraph INT["Rede interna 192.168.100.0/24 · segmento de serviços"]
  end

  NAT(("NAT do VirtualBox<br/>→ internet"))

  DEB["<b>Debian 12 · servidor</b><br/>enp0s3 NAT (internet)<br/>enp0s8 192.168.100.10<br/>enp0s9 192.168.56.10<br/>Console N2 :8000 · BIND9 · Kea<br/>FreeRADIUS · Apache · vsftpd<br/>Postfix · Dovecot · OpenSSH"]
  UBU["<b>Ubuntu · cliente</b><br/>enp0s3 DHCP → 192.168.100.30 (reserva)<br/>host-only 192.168.56.20<br/>Navegador · Remmina · pam_radius"]
  LAB["<b>Desktops sob demanda</b><br/>clones ligados de BASE-LINUX-v1<br/>IP do Kea 192.168.100.100-150"]

  DEB --- NAT
  DEB --- INT
  UBU --- INT
  LAB --- INT
  DEB --- HO
  UBU --- HO
  HO --- AG
  HO --- VRDE
```

| Máquina | Interface | Rede do VirtualBox | Endereço | Papel |
|---|---|---|---|---|
| Debian 12 | `enp0s3` | NAT | DHCP do VirtualBox (normalmente 10.0.2.15) | Saída para a internet; é o gateway dos clientes |
| Debian 12 | `enp0s8` | Rede interna | **192.168.100.10/24** (fixo, perfil NM `lab`) | Todos os serviços de rede e o console |
| Debian 12 | `enp0s9` | Host-only | **192.168.56.10/24** (fixo, perfil NM `lab-hostonly`) | Fala com o agente do laboratório no Windows |
| Ubuntu | `enp0s3` | Rede interna | **192.168.100.30** (reserva no Kea) | Cliente: navegador, `dig`, SSH com RADIUS |
| Ubuntu | host-only | Host-only | **192.168.56.20/24** (fixo) | Cliente RDP (Remmina) dos desktops |
| Windows (host) | VirtualBox Host-Only Adapter | Host-only | **192.168.56.1/24** | Agente :8765 e VRDE :5001-5010 |
| Desktop do lab | NIC 1 | Rede interna | 192.168.100.100-150 (pool do Kea) | Desktop Linux do aluno |

O Ubuntu **não tem placa NAT**: a internet dele passa pelo Debian, que é anunciado como gateway
pelo DHCP (`routers = 192.168.100.10`) e encaminha os pacotes para a `enp0s3`.

## 2. Endereçamento do segmento de serviços (192.168.100.0/24)

| Faixa | Uso |
|---|---|
| `.1` – `.29` | Infraestrutura fixa. `.10` = Debian (o console recusa reservar `.10` e `.20`) |
| `.30` | Ubuntu (reserva por MAC no Kea, criada pelo console) |
| `.100` – `.150` | Pool dinâmico do Kea (desktops do laboratório e clientes novos) |

Opções entregues pelo DHCP: `routers 192.168.100.10`, `domain-name-servers 192.168.100.10`,
`domain-name empresa.test`, concessão de 3600 s.

## 3. Portas e protocolos

| Serviço | Onde escuta | Protocolo / porta | Quem acessa |
|---|---|---|---|
| Console N2 (FastAPI + React) | Debian | TCP 8000 (HTTP) | Navegador do Ubuntu e do Windows |
| DNS (BIND 9) | Debian 192.168.100.10 | UDP/TCP 53 | Ubuntu e desktops (recursão só para 192.168.100.0/24) |
| DHCP (Kea DHCPv4) | Debian `enp0s8` | UDP 67 (servidor) / 68 (cliente) | Ubuntu e desktops |
| RADIUS (FreeRADIUS 3) | Debian | UDP 1812 (autenticação), UDP 1813 (contabilização) | Ubuntu como NAS (`pam_radius_auth`) |
| SSH (OpenSSH) | Debian e Ubuntu | TCP 22 | Console → Debian (canal de administração); usuários RADIUS → Ubuntu |
| HTTP (Apache) | Debian | TCP 80 | `site.empresa.test`, medição de latência |
| FTP (vsftpd) | Debian | TCP 21 + passivas | Aba Arquivos |
| SMTP / IMAP | Debian | TCP 25 / TCP 143 | Aba E-mail |
| Agente do laboratório | Windows 192.168.56.1 | TCP 8765 (HTTP + token Bearer) | Só o Debian 192.168.56.10 (lista de origens permitidas) |
| VRDE (RDP) dos desktops | Windows 192.168.56.1 | TCP 5001-5010 | Remmina no Ubuntu, senha por instância |

## 4. Fluxos (o caminho de cada ação)

### 4.1 Administração: navegador → console → Debian

1. O navegador faz `HTTP` para `192.168.100.10:8000` (sessão por cookie, perfis leitor/operador/admin).
2. O backend abre **SSH para o próprio Debian** (usuário `yuri`, chave, host key conferida) e roda
   **só comandos exatos** liberados no sudoers (`deploy/sudoers/console-n2-servicos`, sem curinga).
3. Toda alteração segue **validar → versionar → aplicar**, e o resultado vai para a auditoria
   (`ok`, `falha` ou `negado`).

### 4.2 DNS (BIND 9)

1. No console, o operador cria `demo IN A 192.168.100.10`.
2. O backend reescreve só o bloco gerenciado da zona `empresa.test`, incrementa o serial do SOA,
   valida com `named-checkzone` e só então recarrega com `rndc reload`. Registros `PTR` vão para
   a zona reversa `100.168.192.in-addr.arpa`, pela mesma aba.
3. No Ubuntu, `dig demo.empresa.test` → consulta UDP 53 para 192.168.100.10 → resposta autoritativa.

### 4.3 DHCP (Kea) — DORA

```
Ubuntu (0.0.0.0:68)            Debian enp0s8 (192.168.100.10:67)
  DHCPDISCOVER  (broadcast) ─────────►
               ◄───────── DHCPOFFER  192.168.100.30 (reserva por MAC)
  DHCPREQUEST   (broadcast) ─────────►
               ◄───────── DHCPACK    + routers, DNS, domain-name, lease 3600 s
```

O console cria a reserva (MAC → IP), valida a configuração candidata com `kea-dhcp4 -t` como usuário
`_kea` e só então aplica. Um IP de infraestrutura (`.10`) é recusado e a recusa fica na auditoria.

### 4.4 RADIUS (FreeRADIUS) — serviço exclusivo

```
usuário ─ssh─► Ubuntu (NAS, pam_radius_auth)
                 │ Access-Request  UDP 1812   User-Name, User-Password (PAP, cifrada com o segredo),
                 │                            NAS-IP-Address 192.168.100.30, Message-Authenticator
                 ▼
               Debian FreeRADIUS ── confere cliente NAS (IP + segredo), usuário e política
                 │ Access-Accept / Access-Reject   (Session-Timeout, Reply-Message)
                 ▼
               Ubuntu libera ou recusa o login ── Accounting-Request UDP 1813 (início/fim)
```

* **Autenticação:** senha guardada como hash SSHA2-256; o console nunca grava a senha em claro.
* **Autorização:** políticas `padrao` (1 h), `visitante` (15 min) e `suspenso` (recusa sempre).
* **Contabilização:** sessões abertas e encerradas aparecem na aba RADIUS.
* **Diagnóstico:** um NAS com segredo diferente gera `Message-Authenticator inválido` e o console
  mostra "Segredo do NAS incorreto"; um IP não cadastrado aparece como "NAS desconhecido".

### 4.5 Laboratório virtual — do pedido ao desktop

1. O operador pede o perfil `p1` (1 vCPU, 1,5 GiB) ou `p2` (2 vCPU, 2 GiB) no console.
2. O backend chama o agente no Windows: `HTTP 192.168.56.10 → 192.168.56.1:8765` com token Bearer.
3. O agente roda `VBoxManage`: clone ligado do snapshot `v1` da `BASE-LINUX-v1`, placa no segmento de serviços (herdada da base),
   VRDE numa porta livre de 5001-5010 com senha por instância (VBoxAuthSimple).
4. O desktop liga, pega IP do Kea (pool `.100-.150`) e grava a propriedade `/ConsoleN2/Ready`;
   o console mostra **Disponível**.
5. No Ubuntu: Remmina `rdp://192.168.56.1:<porta>` com a senha da instância.

Cotas (`.env`): no máximo 2 instâncias, 2 vCPU e 2048 MiB ao mesmo tempo.

## 5. Problemas reais de rede que apareceram (e como foram resolvidos)

| Sintoma | Causa | Solução |
|---|---|---|
| Debian perdeu o IP da `enp0s8`; a aba RADIUS dizia "sem conexão SSH" | Um perfil automático "Wired connection 1" do NetworkManager, sem interface fixa, foi parar na placa nova | Perfis presos à interface (`ifname enp0s8`, `con-name lab`) com prioridade 100 |
| Pedido do laboratório parado em "solicitada" | Debian roteava 192.168.56.1 pela NAT porque `lab-hostonly` estava inativo | `nmcli con up lab-hostonly` com `autoconnect-priority 100`; perfil solto apagado |
| Ubuntu sem internet depois de migrar para DHCP | O Kea não anunciava gateway | Opção `routers 192.168.100.10` no Kea |
| Ubuntu mantinha o IP antigo depois da reserva | Concessão anterior guardada pelo NetworkManager | Apagar o lease em `/var/lib/NetworkManager/` e reconectar |
| Agente do Windows inacessível | Firewall do Norton bloqueando a 8765 | Regra liberando 192.168.56.10 → 192.168.56.1:8765 |
| Login SSH com RADIUS recusado com a senha certa | Segredo do NAS no Ubuntu diferente do cadastrado | Copiar o segredo do console para `/etc/pam_radius_auth.conf` |

## 6. Como verificar a rede

```bash
# Debian
ip -4 -br addr                         # enp0s8 192.168.100.10 · enp0s9 192.168.56.10
systemctl is-active bind9 kea-dhcp4-server freeradius ssh
sudo ss -lunp | grep -E ':53|:67|:1812|:1813'

# Ubuntu
ip -4 addr show enp0s3 && ip route      # 192.168.100.30, default via 192.168.100.10
dig demo.empresa.test +short            # 192.168.100.10
ssh maria@192.168.100.30                # login autenticado pelo RADIUS
```
