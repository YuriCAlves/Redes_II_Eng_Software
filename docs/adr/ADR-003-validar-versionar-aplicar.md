# ADR-003 — Validar e versionar antes de aplicar, sempre

**Status:** aceita · **Data:** novembro de 2026 · **Responsável:** Yuri Carlos Alves

**Contexto:** seção 7.2 exige que "cada configuração tenha versão e validação" e que "uma alteração
inválida deverá ser recusada sem substituir a versão válida".

**Escolha:** todo `_apply()` (DNS e DHCP) segue a mesma sequência: grava em arquivo temporário →
valida com a ferramenta oficial (`named-checkzone` / `kea-dhcp4 -t`) → só então sobrescreve o
arquivo real → recarrega o serviço. A versão anterior (que já era válida) é salva em
`config_versions` **antes** da sobrescrita, nunca depois — assim uma falha no meio do caminho nunca
deixa a tabela de versões inconsistente com o arquivo real.
