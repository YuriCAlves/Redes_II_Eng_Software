# Registros de decisão arquitetural (ADR)

Cada ADR traz contexto, alternativas, escolha, justificativa e consequências (seção 9.3).

| ADR | Decisão | Tema exigido |
|---|---|---|
| [ADR-001](ADR-001-comunicacao-remota-ssh.md) | Comunicação remota por SSH "self-loopback" com sudoers mínimo, não um agente novo | Comunicação remota |
| [ADR-002](ADR-002-bloco-administrado-dns-dhcp.md) | Zona/configuração geridas como "bloco administrado" com marcadores, não um parser completo | DNS/DHCP |
| [ADR-003](ADR-003-validar-versionar-aplicar.md) | Validar e versionar antes de aplicar, sempre | DNS/DHCP (validação) |
| [ADR-004](ADR-004-agente-do-laboratorio.md) | Laboratório virtual: agente HTTP próprio no host físico (Windows), separado do console | Provisionamento de VMs |
| [ADR-005](ADR-005-servico-exclusivo-radius.md) | Serviço exclusivo: RADIUS (FreeRADIUS) em vez de coleta central de eventos | Serviço exclusivo |
| [ADR-006](ADR-006-acesso-remoto-vrde.md) | Acesso ao desktop pelo VRDE do VirtualBox com senha por instância | Provisionamento de VMs (acesso) |
| [ADR-007](ADR-007-controle-de-servicos-e-canal-ssh.md) | Controle de serviços pelo SSH com recuperação armada antes de parar o SSH | Comunicação remota (recuperação) |
