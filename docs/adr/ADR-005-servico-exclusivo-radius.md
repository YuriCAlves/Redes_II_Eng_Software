# ADR-005 — Serviço exclusivo: RADIUS (FreeRADIUS) em vez de coleta central de eventos

**Status:** aceita · **Data:** novembro de 2026 · **Responsável:** Yuri Carlos Alves

**Contexto:** a seção 8.4 exige um serviço exclusivo por categoria, com operação real pelo console,
efeito em cliente real e experimento de desempenho. **Alternativas:** (a) coleta central de eventos
(rsyslog), (b) RADIUS (FreeRADIUS), (c) sincronização de tempo (chrony).
**Escolha:** (b). **Justificativa:** cobre autenticação, autorização e contabilização — mais
operações administrativas reais (clientes NAS, usuários, políticas, sessões) do que (a) ou (c), e
tem efeito facilmente observável no cliente (login aceito/negado). **Consequência:** exige preparar o
Ubuntu como NAS (`pam_radius_auth`) e cuidar de dois segredos sensíveis (segredo do NAS e senhas),
guardados só no Debian e com senha apenas como hash.
