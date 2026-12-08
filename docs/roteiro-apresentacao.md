# Roteiro da apresentação — Projeto Final N2 (até 10 min)

Meta: **8 a 9 minutos**, com folga para não passar de 10. Slides em 3 min, demonstração em 5 min,
fechamento em 30 s.

## Antes de entrar (15 min antes)

1. **Windows:** VirtualBox aberto; agente rodando no cmd normal
   (`.venv\Scripts\python.exe -m uvicorn agent:app --host 192.168.56.1 --port 8765`).
2. **Ligar Debian e depois Ubuntu.** No Debian:
   `ip -4 -br addr` (enp0s8 .100.10 · enp0s9 .56.10) e
   `systemctl is-active bind9 kea-dhcp4-server freeradius ssh`.
3. **Subir o console** no Debian:
   `cd ~/Documentos/Redes_II_Eng_Software/backend && source .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000`.
4. **Já deixar criado um desktop do laboratório** (aba Laboratório → `p1`). Ele leva ~2 min para
   ficar Disponível — não esperar isso ao vivo.
5. **Abas abertas no navegador:** console (logado como `admin1`), GitHub do repositório,
   `docs/rede.md` no GitHub, slides.
6. **No Ubuntu, deixar dois terminais abertos** e o Remmina com a conexão do desktop salva.
7. Conferir que `italo` está na política `padrao` e que o registro `demo` **não** existe no DNS.

## Durante (cronômetro)

| Tempo | O que mostrar | Fala-chave |
|---|---|---|
| 0:00 | **Slide 1 — Evolução** | "Na N1 o console administrava o servidor; na N2 ele passou a administrar a rede." |
| 0:45 | **Slide 2 — Tecnologias** | "Backend FastAPI, frontend React; os serviços são BIND, Kea, FreeRADIUS e VirtualBox." |
| 1:30 | **Slide 3 — Rede detalhada** | Três redes, IPs, portas e o caminho DNS → DHCP → RADIUS → RDP. |
| 2:45 | **Slide 4 — Demonstração** → ir para o console | |
| 3:00 | **Serviços:** tabela com os 8 serviços ativos | "Tudo que eu mudo aqui passa por SSH com comandos exatos no sudoers." |
| 3:30 | **DNS:** criar `demo` → `192.168.100.10`; no Ubuntu `dig demo.empresa.test +short` | "O console valida a zona com named-checkzone antes de aplicar." |
| 4:30 | **DHCP:** aba DHCP (reserva `.30`); no Ubuntu `ip route` | "O Ubuntu saiu do IP fixo; o Kea entrega IP, gateway e DNS." |
| 5:15 | **RADIUS:** no Ubuntu `ssh maria@192.168.100.30` → entra; aba RADIUS mostra **Aceita** | "O login do Ubuntu é autenticado no Debian, por UDP 1812." |
| 6:00 | Mudar `italo` para **suspenso** → `ssh italo@192.168.100.30` → recusado | "Autorização: a política bloqueia mesmo com a senha certa." |
| 6:45 | **Laboratório:** desktop Disponível → Remmina abre o XFCE | "Clone ligado criado sob demanda pelo agente no Windows." |
| 7:30 | **Auditoria:** as ações da demo com ok/falha/negado | |
| 7:50 | **GitHub:** README e `docs/rede.md` | "Documentação completa e testes automatizados no repositório." |
| 8:15 | Encerrar | "Obrigado — perguntas?" |

## Se algo falhar ao vivo

* **Console fora do ar:** `pkill -f "uvicorn app.main:app"` e subir de novo (passo 3).
* **`dig` sem resposta:** `sudo systemctl restart bind9`, ou mostrar a aba Serviços reiniciando o bind9.
* **SSH da maria recusado:** mostrar o evento na aba RADIUS (o próprio console explica o motivo) e seguir.
* **Laboratório lento:** mostrar a instância já criada no passo 4 e o Remmina; não esperar ao vivo.
* **Tempo acabando:** pular o `italo` e o Laboratório, ir direto para a Auditoria e o GitHub.

## Depois

Voltar `italo` para `padrao` e apagar o registro `demo` (ou deixar, não atrapalha).
