# ADR-004 — Laboratório virtual: agente HTTP próprio no host físico (Windows), separado do console

**Status:** aceita · **Data:** novembro de 2026 · **Responsável:** Yuri Carlos Alves

**Contexto:** o VirtualBox roda no host físico (Windows); o console, no Debian virtualizado. A
seção 8.3 exige agente no host, solicitações autenticadas, nenhum comando livre e separação entre
console, provisionador e executor.

**Alternativas:** (a) backend chamando `VBoxManage` por SSH no Windows; (b) API web do VirtualBox
(`vboxwebsrv`/SOAP); (c) agente próprio em FastAPI com operações fixas.

**Escolha:** (c). **Justificativa:** (a) exigiria um servidor SSH no Windows e transformaria cada
operação em linha de comando remota; (b) expõe a API inteira do VirtualBox, inclusive operações
sobre a base e as VMs do Debian/Ubuntu. O agente próprio expõe só inventariar, clonar, configurar,
iniciar, consultar, desligar e excluir; valida UUID, nome, perfil, porta e imagem; chama o
`VBoxManage` com argumentos separados e timeout; aceita só o token e a origem do Debian; e recusa
VMs sem a marca `ConsoleN2/Managed` ou de outra operação. **Consequências:** mais um processo para
instalar no host (roteiro L5) e um token a proteger; o estado continua no VirtualBox (marcas em
`extradata`), então o agente é sem estado e pode reiniciar a qualquer momento.

**Provisionador:** fila persistente no próprio banco do console (uma thread no backend percorre as
instâncias em estado não final). Escolhida no lugar de Celery/Redis por não exigir serviços novos
no Debian; a reconciliação a cada volta substitui a "retomada de tarefa" de uma fila externa.
