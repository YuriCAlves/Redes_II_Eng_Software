# Roteiro da apresentação — Projeto Final N2 (até 10 min)

Segue a divisão de tempo sugerida na seção 13 do enunciado. Meta: **9 minutos**, com 1 de folga.

## Antes de entrar (15 min antes)

1. **Windows:** agente rodando no cmd normal:
   ```cmd
   cd /d "C:\Users\yuric_70kcvsz\Redes_II_Eng_Software-main\labagent"
   .venv\Scripts\python.exe -m uvicorn agent:app --host 192.168.56.1 --port 8765
   ```
2. **Ligar o Debian e depois o Ubuntu.** No Debian, como `yuri`:
   ```bash
   sudo nmcli con up lab; sudo nmcli con up lab-hostonly; systemctl is-active bind9 kea-dhcp4-server freeradius ssh
   cd ~/Documentos/Redes_II_Eng_Software && git pull && cd backend && . .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
3. **Ubuntu com o IP `.30`:** `ip -4 addr show enp0s3`. Se não for, use "Restaurar" na aba DHCP e renove.
4. **Não deixar desktop ligado antes:** o teto de memória do laboratório (`CONSOLE_LAB_MAX_MEMORY_MB=2048`)
   só comporta um desktop `p1` por vez. O pedido feito no início fica pronto em ~2 min (medido: 115 s),
   antes de chegar a vez do laboratório. Faça um ensaio antes, para confirmar que o pedido fica pronto.
5. **Abas abertas:** console (admin1), GitHub (README e `docs/rede.md`), slides.
6. **Ubuntu:** 2 terminais abertos e o Remmina com a conexão do desktop salva.
7. **Conferir:** `italo` desbloqueado e o registro `demo` apagado no DNS.

## Durante

| Tempo | O que mostrar | Fala-chave |
|---|---|---|
| **0:00** | Aba **Laboratório** → pedir um desktop `p1` **agora** (ele roda enquanto o resto acontece) | "Já deixo o desktop sendo criado; ele leva uns 2 minutos." |
| 0:10 | **Slide 1 — Evolução** | Problema: serviços operados à mão, sem rastro. Aplicação: laboratórios do **IFCE campus Acopiara**. N1 → os 4 incrementos da N2. |
| 0:50 | **Slide 2 — Tecnologia** | FastAPI + React; BIND, Kea, FreeRADIUS; VirtualBox com agente próprio. Só comandos exatos no sudoers. |
| 1:30 | **Slides 3 e 4 — Rede** | Duas redes, IPs e portas; o caminho de DNS, DHCP (4 etapas), RADIUS e RDP. |
| **2:30** | **DNS:** criar `demo` → `192.168.100.10`; no Ubuntu `dig demo.empresa.test +short` e `dig inexistente.empresa.test` (NXDOMAIN) | "O console valida com named-checkzone antes de aplicar." |
| 3:30 | **DHCP:** aba DHCP (sub-rede, reserva `.30`, concessão); no Ubuntu `ip route` | "O Ubuntu saiu do IP fixo; o Kea entrega IP, gateway e DNS." |
| **4:30** | **Laboratório:** o pedido do início já está em Disponível (se não, mostrar o estado real e o progresso). Mostrar cota e capacidade → Remmina → `hostnamectl` no desktop → no fim, **Excluir** | "Clone ligado da base, com hostname e MAC próprios e prontidão verificada." |
| **7:00** | **RADIUS:** `ssh maria@192.168.100.30` entra; **Bloquear** `italo` → `ssh italo` recusado; aba Eventos | "Autenticação, autorização e contabilização (UDP 1812/1813)." Resultado do experimento, se já houver. |
| **8:00** | **Auditoria:** as ações da demo com `ok`, `falha` e `negado`. Citar a recuperação do SSH (ADR-007) | "Tudo fica registrado, inclusive o que foi recusado." |
| **8:40** | **GitHub:** README (versão e limitações), `docs/`, `evidencias/`, tag `entrega-final-n2` | "Documentação, testes e evidências estão no repositório." |
| 9:10 | Encerrar | "Obrigado. Perguntas?" |

## Se algo falhar ao vivo

* **Console fora do ar:** `pkill -f "uvicorn app.main:app"` e subir de novo.
* **`dig` sem resposta:** aba Serviços → reiniciar `bind9`.
* **SSH da maria recusado:** abrir a aba RADIUS → Eventos (o motivo aparece) e seguir.
* **Desktop novo não ficou pronto:** mostrar o estado real, as transições e a auditoria; o print `T-VDI-01.png` comprova o acesso.
* **Tempo acabando:** pular o `italo` e ir direto para Auditoria e GitHub.
* **Não parar o ssh durante a demo:** o painel fica 2 minutos sem conseguir agir.

## Depois

Desbloquear o `italo`, apagar o `demo` e excluir os desktops criados.
