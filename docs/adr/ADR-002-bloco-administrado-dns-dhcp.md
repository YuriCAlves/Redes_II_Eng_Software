# ADR-002 — Zona/configuração geridas como "bloco administrado" com marcadores, não um parser completo

**Status:** aceita · **Data:** novembro de 2026 · **Responsável:** Yuri Carlos Alves

**Contexto:** BIND e Kea têm formatos de arquivo diferentes (zona RFC1035 vs. JSON), e um parser
genérico de zona (comentários, diretivas `$ORIGIN`, múltiplos formatos de registro) é um projeto por
si só, com risco real de corromper a zona do SOA.

**Alternativas:** (a) parser completo de zona, (b) um bloco delimitado por marcadores que o console
possui inteiramente, com o cabeçalho (TTL/SOA/NS) escrito uma única vez à mão pelo aluno.

**Escolha:** (b) para o DNS; para o DHCP, como a configuração já é JSON, o console lê/escreve o
objeto inteiro, mexendo só no array `reservations` da sub-rede. **Consequência:** simplicidade e
segurança (o SOA nunca é tocado por um bug de serialização) ao custo de uma preparação manual única
documentada em `docs/instalacao.md`; isso é equivalente ao que a seção 8.1 já pede ("implementar uma zona... com
SOA/NS... incluir MX") como configuração inicial.
