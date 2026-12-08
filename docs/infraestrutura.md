# Infraestrutura e máquinas virtuais

Complementa [`rede.md`](rede.md), que tem a topologia, as portas e os fluxos. Aqui ficam o
inventário das VMs, o que mudou desde a N1, a migração do cliente para DHCP e como recriar o
ambiente.

## 1. Host físico

| Item | Valor |
|---|---|
| Sistema | Windows (conta do usuário que administra as VMs) |
| Hipervisor | Oracle VirtualBox **7.2.16**, com VRDP no pacote base (sem Extension Pack) |
| RAM total | 9,9 GiB |
| Firewall | Norton, com regra liberando `192.168.56.10 → 192.168.56.1:8765` (agente) |
| Agente do laboratório | `labagent/` em `C:\Users\<usuário>\Redes_II_Eng_Software-main\labagent`, escutando em `192.168.56.1:8765` |

## 2. Máquinas virtuais

Os valores de vCPU, RAM e disco saem de `VBoxManage showvminfo "<VM>" --machinereadable` no host
(chaves `cpus`, `memory` e o tamanho do `.vdi`). Os campos marcados com *(conferir)* precisam ser
preenchidos com a saída desse comando no ambiente real.

| VM | Sistema | vCPU | RAM | Adaptadores (modo → interface → endereço) | MAC relevante |
|---|---|---|---|---|---|
| **Debian-Sevidor** (`servidor-teste`) | Debian 12 | *(conferir)* | *(conferir)* | NAT → `enp0s3` → 10.0.2.15 (DHCP do VirtualBox) · Rede interna → `enp0s8` → **192.168.100.10/24** (fixo, perfil NM `lab`) · Host-only → `enp0s9` → **192.168.56.10/24** (fixo, perfil NM `lab-hostonly`) | — |
| **Ubuntu-Cliente** | Ubuntu Desktop | *(conferir)* | *(conferir)* | Rede interna → `enp0s3` → **192.168.100.30** (DHCP, reserva) · Host-only → `enp0s8` → **192.168.56.20/24** (fixo) | `08:00:27:de:b6:fa` (`enp0s3`, chave da reserva) |
| **BASE-LINUX-v1** | Debian + XFCE (snapshot `v1`) | — (desligada; cada clone recebe o perfil) | — | Rede interna (segmento de serviços) | MAC regenerado em cada clone |
| **LAB-\<dono\>-\<id\>** (clones) | Clone ligado do snapshot `v1` | perfil p1: 1 · p2: 2 | p1: 1536 MiB · p2: 2048 MiB | Rede interna → IP do pool `.100–.150` · VRDE no host `192.168.56.1:5001–5010` | Novo por instância |

**Perfis do laboratório.** O enunciado sugere 1 vCPU/2 GiB e 2 vCPU/4 GiB. Com 9,9 GiB no host e o
Debian e o Ubuntu ligados, 4 GiB por desktop não cabem com margem, então os perfis ficaram em
1 vCPU/1,5 GiB e 2 vCPU/2 GiB. O teto é de 2 instâncias, 2 vCPU e 2048 MiB ao mesmo tempo
(`.env`: `CONSOLE_LAB_MAX_*`). A justificativa também está em `backend/app/lab_catalog.json`.

## 3. Endereçamento e DNS

| Nome | Tipo | Valor |
|---|---|---|
| `site.empresa.test` | A | 192.168.100.10 |
| `mail.empresa.test` | A | 192.168.100.10 |
| `ftp.empresa.test` | A | 192.168.100.10 |
| `console.empresa.test` | A | 192.168.100.10 *(criar pelo console, se ainda não existir)* |
| `empresa.test` | MX 10 | `mail.empresa.test.` |
| `10.100.168.192.in-addr.arpa` | PTR | `site.empresa.test.` e `mail.empresa.test.` |

O BIND só responde com recursão para `192.168.100.0/24` e localhost, então não é um resolvedor aberto.

## 4. O que mudou desde a N1

| Situação | Item |
|---|---|
| **Preservado** | Apache, vsftpd, Postfix, Dovecot, OpenSSH; Debian em `192.168.100.10`; console FastAPI + React + SQLite |
| **Alterado** | Ubuntu: de IP fixo `192.168.100.20` para **DHCP com reserva `.30`**. O Ubuntu passou a usar o DNS interno entregue pelo DHCP em vez do arquivo `hosts`. O console ganhou o controle de serviços e um novo visual |
| **Acrescentado** | BIND 9, Kea DHCPv4, FreeRADIUS (+ `pam_radius_auth` no Ubuntu), rede host-only `192.168.56.0/24` (Debian, Ubuntu e host), agente do laboratório no Windows, imagem-base `BASE-LINUX-v1` |

## 5. Migração do Ubuntu para DHCP e reversão

**Antes (N1):** perfil "Wired connection 1" com IPv4 manual `192.168.100.20/24`, sem gateway, e
nomes resolvidos pelo `/etc/hosts`.

**Migração**, no Ubuntu, pelo NetworkManager e com o console da VM aberto:
```bash
nmcli -g ipv4.method,ipv4.addresses con show "Wired connection 1"   # registrar o estado anterior
sudo nmcli con mod "Wired connection 1" ipv4.method auto ipv4.addresses "" ipv4.gateway "" \
     ipv4.ignore-auto-dns no ipv4.dns ""
sudo nmcli con up "Wired connection 1"
ip -4 addr show enp0s3; ip route; resolvectl dns enp0s3
```
Se houver entradas de teste de `empresa.test` no `/etc/hosts`, retire só elas, guardando uma cópia
(`sudo cp /etc/hosts /etc/hosts.n1`), para que o teste do DNS interno não fique mascarado.

**Reversão**, se o DHCP falhar:
```bash
sudo nmcli con mod "Wired connection 1" ipv4.method manual ipv4.addresses 192.168.100.20/24
sudo nmcli con up "Wired connection 1"
```

## 6. Roteamento

O Kea anuncia `routers = 192.168.100.10`, e o Debian encaminha o tráfego do segmento interno para
a NAT (`enp0s3`). Por isso o Ubuntu, que não tem placa NAT, chega à internet. Para conferir no
Debian:
```bash
sysctl net.ipv4.ip_forward                 # deve ser 1
sudo nft list ruleset | grep -i masquerade || sudo iptables -t nat -S | grep -i masquerade
```

## 7. Dependências entre serviços

```
Kea (DHCP) ──entrega──▶ IP, gateway e DNS do Ubuntu e dos desktops
BIND (DNS) ◀──consulta── Ubuntu, desktops e console
FreeRADIUS ◀──Access-Request── Ubuntu (pam_radius) · depende do cliente NAS cadastrado
Console ──SSH──▶ Debian (sudoers) · ──HTTP+token──▶ agente ──VBoxManage──▶ VirtualBox
Desktops ──precisam de──▶ Kea (IP) e agente (criação/RDP)
```

## 8. Recriar o ambiente

1. **Debian:** instalar o Debian 12 com 3 adaptadores (NAT, rede interna, host-only). Criar os perfis do NetworkManager presos à interface:
   ```bash
   sudo nmcli con add type ethernet ifname enp0s8 con-name lab ipv4.method manual ipv4.addresses 192.168.100.10/24 ipv4.never-default yes ipv6.method disabled connection.autoconnect-priority 100
   sudo nmcli con add type ethernet ifname enp0s9 con-name lab-hostonly ipv4.method manual ipv4.addresses 192.168.56.10/24 ipv4.never-default yes ipv6.method disabled connection.autoconnect-priority 100
   ```
   Apague qualquer perfil "Wired connection" solto, porque ele pode tomar uma placa nova.
2. **Serviços e console:** seguir [`instalacao.md`](instalacao.md) (pacotes, zona, Kea, FreeRADIUS, sudoers, `.env`, usuários).
3. **Ubuntu:** um adaptador na rede interna (DHCP) e um na host-only (`192.168.56.20/24` fixo). Instalar `libpam-radius-auth` e Remmina ([`radius.md`](radius.md), checkpoint R4).
4. **Host:** VirtualBox, rede host-only `192.168.56.1/24` sem DHCP, imagem-base e agente ([`laboratorio-virtual.md`](laboratorio-virtual.md), checkpoints L1–L5).
