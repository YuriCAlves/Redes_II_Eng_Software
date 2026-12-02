"""Parte 2 - controle de serviços (iniciar / parar / reiniciar).

Mesmo padrão de DNS/DHCP/RADIUS: SSH de volta ao Debian e `sudo -n` com
comandos EXATOS do sudoers (serviço e ação só de listas brancas, nada do
usuário vira texto de shell). Depois da ação o estado é conferido de novo
pelo systemd (verificação pós-ação) e tudo vai para a auditoria.

Parar o SSH corta o canal que o próprio console usa. Por isso, antes do
`stop ssh`, o console arma um timer transitório do systemd que religa o
sshd sozinho em SSH_RECOVERY_SECONDS; se não conseguir armar, não para.
"""
import logging
import threading
import time

from . import audit, collectors, config, ssh_client
from .errors import Conflict, InvalidInput, ServiceError

log = logging.getLogger(__name__)
_lock = threading.Lock()

ACTION_LABEL = {"start": "iniciar", "stop": "parar", "restart": "reiniciar"}
EXPECTED = {"start": "ativo", "stop": "inativo", "restart": "ativo"}

# O que o operador perde ao parar cada serviço (mostrado na confirmação do frontend).
IMPACT = {
    "apache2": "o site HTTP (porta 80) e a medição de latência ficam fora do ar.",
    "vsftpd": "a aba Arquivos (FTP, porta 21) deixa de funcionar.",
    "postfix": "o envio de e-mail (SMTP, porta 25) para.",
    "dovecot": "a leitura da caixa de e-mail (IMAP, porta 143) para.",
    "ssh": "o console perde o canal SSH (DNS, DHCP, RADIUS, logs). "
           f"O sshd volta sozinho em {config.SSH_RECOVERY_SECONDS}s.",
    "bind9": "a resolução de nomes de empresa.test (DNS, porta 53) para para todos os clientes.",
    "kea-dhcp4-server": "clientes novos ou com concessão vencida não recebem IP (DHCP).",
    "freeradius": "logins autenticados por RADIUS (ex.: SSH no Ubuntu) são recusados.",
}


def catalog() -> dict:
    return {
        "services": [{"name": s, "impact_stop": IMPACT.get(s, "")} for s in config.SERVICES],
        "actions": list(config.SERVICE_ACTIONS),
        "host": config.SERVICE_HOST,
        "ssh_recovery_seconds": config.SSH_RECOVERY_SECONDS,
    }


def control_command(service: str, action: str) -> list[str]:
    if service not in config.SERVICES:
        raise InvalidInput("Serviço fora da lista permitida.")
    if action not in config.SERVICE_ACTIONS:
        raise InvalidInput("Ação inválida (use start, stop ou restart).")
    return ["sudo", "-n", "/usr/bin/systemctl", action, service]


def ssh_recovery_commands() -> list[list[str]]:
    """1) descarta um timer antigo (já disparado ou pendente) com o mesmo nome;
    2) arma o novo. Sem "=" nos argumentos: no sudoers "=" é caractere especial."""
    unit = config.SSH_RECOVERY_UNIT
    return [
        ["sudo", "-n", "/usr/bin/systemctl", "stop", f"{unit}.timer"],
        ["sudo", "-n", "/usr/bin/systemd-run", "--on-active", str(config.SSH_RECOVERY_SECONDS),
         "--unit", unit, "/usr/bin/systemctl", "start", "ssh"],
    ]


def _wait_state(service: str, expected: str, timeout: float) -> dict:
    deadline = time.monotonic() + timeout
    state = collectors._service_state(service)
    while state["status"] != expected and time.monotonic() < deadline:
        time.sleep(0.5)
        state = collectors._service_state(service)
    return state


def control(user: dict, service: str, action: str) -> dict:
    argv = control_command(service, action)  # valida antes de qualquer conexão
    target = f"{service} ({ACTION_LABEL[action]})"
    if not _lock.acquire(blocking=False):
        raise Conflict("Outra ação de serviço está em andamento; aguarde.")
    try:
        before = collectors._service_state(service)
        recovery = None
        client = ssh_client.connect()
        try:
            if service == "ssh" and action == "stop":
                clear, arm = ssh_recovery_commands()
                ssh_client.run(client, clear, timeout=15)  # não existir não é erro
                rc, _out, err = ssh_client.run(client, arm, timeout=15)
                if rc != 0:
                    log.warning("timer de recuperação do ssh falhou: %s", err.strip()[:200])
                    raise Conflict("Não foi possível armar a recuperação automática do SSH; "
                                   "o SSH NÃO foi parado.")
                recovery = config.SSH_RECOVERY_SECONDS
            rc, _out, err = ssh_client.run(client, argv, timeout=60)
        finally:
            client.close()
        if rc != 0:
            log.warning("systemctl %s %s rc=%s: %s", action, service, rc, err.strip()[:200])
            raise ServiceError(f"O systemd recusou {ACTION_LABEL[action]} {service} (veja os logs do serviço).")
        after = _wait_state(service, EXPECTED[action], config.SERVICE_VERIFY_TIMEOUT)
        verified = after["status"] == EXPECTED[action]
        detail = f"{target}: {before['status']} -> {after['status']}"
        if recovery:
            detail += f"; recuperação automática em {recovery}s"
        if not verified:
            audit.record(user=user, resource="services", action=f"service.{action}", result="falha",
                         detail=f"{detail} (esperado {EXPECTED[action]})"[:500])
        else:
            audit.record(user=user, resource="services", action=f"service.{action}", detail=detail[:500])
        return {"service": service, "action": action, "before": before, "after": after,
                "verified": verified, "expected": EXPECTED[action], "ssh_recovery_seconds": recovery}
    except ServiceError as exc:
        audit.record(user=user, resource="services", action=f"service.{action}", result="falha",
                     detail=f"{target}: {exc.message}"[:500])
        raise
    finally:
        _lock.release()
