# ADR-007 — Controle de serviços pelo SSH com recuperação armada antes de parar o SSH

**Status:** aceita · **Data:** dezembro de 2026 · **Responsável:** Yuri Carlos Alves

**Contexto:** a seção 6 ("Controle do próprio canal SSH") exige que, se o backend depender só de SSH,
parar o SSH não deixe o painel sem caminho de volta: é preciso um agente independente ou uma
recuperação local previamente armada e verificável, e o painel deve indicar a indisponibilidade e o
restabelecimento.

**Alternativas:** (a) um segundo agente HTTP no Debian, rodando como root, só para ligar o SSH;
(b) proibir parar o SSH pelo painel; (c) antes do `systemctl stop ssh`, armar pelo próprio SSH um
timer transitório do systemd que religa o sshd sozinho.

**Escolha:** (c). O console roda, por comandos exatos do sudoers,
`systemctl stop console-n2-ssh-rescue.timer` (descarta um timer antigo) e
`systemd-run --on-active 120 --unit console-n2-ssh-rescue /usr/bin/systemctl start ssh`; só se esse
timer for armado com sucesso ele executa `systemctl stop ssh`.

**Justificativa:** (a) cria um novo serviço privilegiado e outra superfície de ataque; (b) não cumpre
"iniciar, parar e reiniciar SSH". (c) não acrescenta processos permanentes, usa só o systemd e é
verificável (`systemctl list-timers console-n2-ssh-rescue.timer`).

**Consequências:** durante até 120 s o painel não consegue executar nenhuma ação (todas dependem do
SSH); a aba Serviços mostra esse estado com o tempo restante e bloqueia os botões. O console da VM
continua como contingência documentada (`sudo systemctl start ssh`). Comprovado em 08/12/2026: o ssh
parado às 16:56:08 voltou sozinho, e as ações seguintes funcionaram (Auditoria).
