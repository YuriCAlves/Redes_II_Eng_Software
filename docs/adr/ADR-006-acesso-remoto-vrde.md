# ADR-006 — Acesso ao desktop pelo VRDE do VirtualBox com senha por instância

**Status:** aceita · **Data:** novembro de 2026 · **Responsável:** Yuri Carlos Alves

**Contexto:** o desktop precisa de acesso remoto pelo Ubuntu (RDP/VNC) e a prontidão deve ser
verificável. **Alternativas:** (a) xrdp dentro do convidado; (b) VNC no convidado; (c) VRDE do
VirtualBox (RDP servido pelo hipervisor) com `VBoxAuthSimple`.

**Escolha:** (c). **Justificativa:** não depende da rede do convidado para o acesso (o RDP é do
host), não exige servidor gráfico remoto na imagem e permite porta e senha próprias por instância
(o Debian envia só o SHA-256 da senha). A prontidão combina o hipervisor (`running` + porta RDP
respondendo) com um sinal do convidado (`/ConsoleN2/Ready`, gravado pelo script de 1ª inicialização
depois da personalização). **Consequências:** usa o servidor VRDP que vem no pacote base do VirtualBox desde a 7.2.6
(no 7.2.16 do host, sem Extension Pack) e a biblioteca `VBoxAuthSimple`; o acesso é RDP sem TLS,
restrito à rede host-only e à origem do Ubuntu pelo firewall do Windows.
