"""Parte 2 - controle de serviços: lista branca, sudoers exato, recuperação do SSH,
verificação pós-ação e auditoria (ok / falha / negado)."""
import os
import tempfile

import pytest

_tmp = tempfile.mkdtemp()
os.environ.setdefault("CONSOLE_DB_PATH", os.path.join(_tmp, "svc.db"))

from app import audit, config, db, service_control as sc  # noqa: E402
from app.errors import Conflict, InvalidInput, ServiceError  # noqa: E402
from sudoers_rules import allowed_commands, sudo_commands  # noqa: E402

USER = {"id": 1, "username": "otavio", "role": "operador"}


@pytest.fixture
def tmpdb(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "t.db")
    db.init_db()


class FakeSsh:
    def __init__(self, monkeypatch, rc=0, arm_rc=0, states=("ativo", "inativo")):
        self.commands = []
        self.rc, self.arm_rc = rc, arm_rc
        self.states = list(states)
        monkeypatch.setattr(sc.ssh_client, "connect", lambda: self)
        monkeypatch.setattr(sc.ssh_client, "run", self.run)
        monkeypatch.setattr(sc.collectors, "_service_state", self.state)
        monkeypatch.setattr(config, "SERVICE_VERIFY_TIMEOUT", 0.0)

    def state(self, name):
        st = self.states.pop(0) if len(self.states) > 1 else self.states[0]
        return {"name": name, "status": st}

    def run(self, _client, argv, timeout=15, input=None):
        self.commands.append(argv)
        if "systemd-run" in " ".join(argv):
            return (self.arm_rc, "", "")
        return (self.rc, "", "")

    def close(self):
        pass


def _audit_rows():
    with db.get_db() as con:
        return [dict(r) for r in con.execute("SELECT action, result, detail FROM audit_log ORDER BY id")]


def test_new_part2_services_are_monitored():
    for s in ("bind9", "kea-dhcp4-server", "freeradius"):
        assert s in config.SERVICES
    assert config.SERVICE_PORTS["bind9"] == 53


@pytest.mark.parametrize("service,action", [("mysql", "stop"), ("ssh; id", "stop"), ("apache2", "kill"), ("apache2", "reload")])
def test_only_whitelisted_service_and_action(service, action):
    with pytest.raises(InvalidInput):
        sc.control_command(service, action)


def test_every_control_command_is_in_sudoers():
    allowed = allowed_commands()
    cmds = [sc.control_command(s, a) for s in config.SERVICES for a in config.SERVICE_ACTIONS]
    cmds += sc.ssh_recovery_commands()
    for c in sudo_commands(cmds):
        assert c in allowed, c


def test_stop_verifies_and_audits(tmpdb, monkeypatch):
    ssh = FakeSsh(monkeypatch, states=("ativo", "inativo"))
    out = sc.control(USER, "apache2", "stop")
    assert out["verified"] and out["after"]["status"] == "inativo"
    assert ssh.commands == [["sudo", "-n", "/usr/bin/systemctl", "stop", "apache2"]]
    row = _audit_rows()[-1]
    assert row["action"] == "service.stop" and row["result"] == "ok" and "ativo -> inativo" in row["detail"]


def test_unverified_action_is_audited_as_failure(tmpdb, monkeypatch):
    FakeSsh(monkeypatch, states=("inativo", "falha"))
    out = sc.control(USER, "bind9", "start")
    assert out["verified"] is False
    assert _audit_rows()[-1]["result"] == "falha"


def test_systemctl_refusal_raises_and_audits(tmpdb, monkeypatch):
    FakeSsh(monkeypatch, rc=1)
    with pytest.raises(ServiceError):
        sc.control(USER, "freeradius", "restart")
    assert _audit_rows()[-1]["result"] == "falha"


def test_stopping_ssh_arms_recovery_first(tmpdb, monkeypatch):
    ssh = FakeSsh(monkeypatch, states=("ativo", "inativo"))
    out = sc.control(USER, "ssh", "stop")
    joined = [" ".join(c) for c in ssh.commands]
    arm = next(i for i, c in enumerate(joined) if "systemd-run" in c)
    stop = joined.index("sudo -n /usr/bin/systemctl stop ssh")
    assert arm < stop
    assert out["ssh_recovery_seconds"] == 120


def test_ssh_not_stopped_without_recovery(tmpdb, monkeypatch):
    ssh = FakeSsh(monkeypatch, arm_rc=1)
    with pytest.raises(Conflict):
        sc.control(USER, "ssh", "stop")
    assert ["sudo", "-n", "/usr/bin/systemctl", "stop", "ssh"] not in ssh.commands
    assert _audit_rows()[-1]["result"] == "falha"
