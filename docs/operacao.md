# Implantação, atualização e operação

Cada comando diz **em qual máquina** e **com qual usuário** roda. O passo a passo detalhado de cada
serviço está em [`instalacao.md`](instalacao.md).

## 1. Versões

| Componente | Versão usada |
|---|---|
| Debian (servidor) | 12, Python 3.11 |
| Backend | FastAPI ≥ 0.110, Uvicorn ≥ 0.29, Pydantic 2, argon2-cffi, Paramiko ≥ 3.4, dnspython ≥ 2.6 (`backend/requirements.txt`) |
| Frontend | React 18.3, Vite 5.4, Chart.js. O build (`frontend/dist`) vai versionado, então o Debian não precisa de Node |
| Serviços | BIND 9, Kea DHCPv4, FreeRADIUS 3.0 (pacotes do Debian 12) |
| Host | Windows, VirtualBox 7.2.16, Python 3 para o agente (`labagent/requirements.txt`) |

## 2. Implantação a partir de um clone limpo

**Debian, usuário `yuri`:**
```bash
cd ~/Documentos
git clone https://github.com/YuriCAlves/Redes_II_Eng_Software.git
cd Redes_II_Eng_Software
git checkout entrega-final-n2                    # a versão avaliada
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env && chmod 600 .env           # preencher com os valores do ambiente
python -m pytest -q                              # 216 testes devem passar
python create_user.py admin1 admin               # pede a senha
```
Os serviços (zona do BIND, Kea, FreeRADIUS, sudoers e chave SSH) seguem [`instalacao.md`](instalacao.md).
O banco é criado e migrado sozinho na primeira partida (`init_db`).

**Segredos locais**, que nunca vão para o Git:

| Onde | O quê |
|---|---|
| `backend/.env` | Senhas de FTP/IMAP, token do agente, segredo de teste do RADIUS |
| `~/.ssh/` do yuri | Chave do canal SSH |
| `backend/known_hosts` | Host key do Debian (`scripts/registrar_host_key.sh`) |
| `backend/tls/` | Certificado HTTPS |
| `labagent/agent.json` (Windows) | Token do agente, igual ao do `.env` |

**Executar o console (Debian, `yuri`):**
```bash
cd ~/Documentos/Redes_II_Eng_Software/backend && . .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Com HTTPS:**
```bash
./deploy/tls/gerar-certificado.sh                # uma vez, na raiz do repositório
echo "CONSOLE_COOKIE_SECURE=1" >> backend/.env
cd backend && . .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8443 --ssl-keyfile tls/console.key --ssl-certfile tls/console.crt
```
Acesse `https://192.168.100.10:8443` e aceite o certificado autoassinado, conferindo a impressão
digital que o script mostrou. Como serviço do systemd: [`deploy/systemd/console-n2.service`](../deploy/systemd/console-n2.service).

**Agente (Windows, cmd normal, usuário dono das VMs):**
```cmd
cd /d "C:\Users\<usuário>\Redes_II_Eng_Software-main\labagent"
.venv\Scripts\python.exe -m uvicorn agent:app --host 192.168.56.1 --port 8765
```

**Teste de saúde:**
```bash
curl -s http://192.168.100.10:8000/api/health                          # {"status":"ok"}
systemctl is-active bind9 kea-dhcp4-server freeradius ssh              # 4× active
```
No Windows: `curl http://192.168.56.1:8765/v1/health` deve responder **403 "Origem não autorizada"**.
Isso prova que o agente está no ar e só aceita o Debian. Do Debian sem token, a resposta é 401.

## 3. Atualização, backup e volta de versão

**Backup antes de atualizar (Debian, `yuri`):**
```bash
cd ~/Documentos/Redes_II_Eng_Software
cp backend/console.db backend/console.db.$(date +%Y%m%d-%H%M)
sudo tar czf ~/backup-config-$(date +%Y%m%d).tgz /etc/bind /etc/kea /etc/freeradius/3.0/console-n2 /etc/sudoers.d/console-n2-*
```

**Atualizar:**
```bash
git fetch --tags && git pull
cd backend && . .venv/bin/activate && pip install -r requirements.txt && python -m pytest -q
pkill -f "uvicorn app.main:app"; uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Se o sudoers mudou: `sudo visudo -cf deploy/sudoers/console-n2-servicos && sudo install -o root -g root -m 440 deploy/sudoers/console-n2-servicos /etc/sudoers.d/`.

**Voltar para a versão anterior:**
```bash
git checkout <tag-ou-commit-anterior>
pkill -f "uvicorn app.main:app"; cd backend && . .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000
```
As migrações só **acrescentam** colunas com valor padrão, então a versão anterior lê o banco novo.
Se precisar, restaure a cópia `console.db.<data>`. As configurações dos serviços voltam com o botão
**Restaurar** de cada aba ou com o `tar` do backup.

## 4. Manual operacional

| Tarefa | Como |
|---|---|
| Iniciar, parar, reiniciar serviços | Aba **Serviços** (operador+). Pela VM: `sudo systemctl start\|stop\|restart <serviço>` |
| Ver logs | Aba **Logs** (journal por serviço). Pela VM: `sudo journalctl -u <serviço> -n 50 --no-pager` |
| Restaurar configuração | Botão **Restaurar** nas abas DNS, DHCP e RADIUS (volta à versão válida anterior) |
| Recuperar o SSH parado | Automático em 120 s. Contingência no console da VM: `sudo systemctl start ssh` |
| Senha do admin esquecida | Debian: `python create_user.py admin1 admin`, que redefine a senha |
| Login bloqueado por tentativas | Esperar 5 min, ou reiniciar o console (o contador é em memória) |
| Repetir os testes | Automatizados: `pytest -q` (backend e `labagent`). Funcionais: [`testes.md`](testes.md) |

**Diagnóstico rápido:**

| Sintoma | Causa provável | Ação |
|---|---|---|
| Abas DNS/DHCP/RADIUS: "sem conexão SSH" | `enp0s8` sem IP ou sshd parado | `sudo nmcli con up lab`; `sudo systemctl start ssh` |
| Laboratório parado em "solicitada" | Agente desligado ou `enp0s9` sem IP | Subir o agente; `sudo nmcli con up lab-hostonly` |
| Ubuntu sem IP ou com IP errado | Lease antigo no NetworkManager | `sudo rm -f /var/lib/NetworkManager/*enp0s3*.lease; sudo nmcli device connect enp0s3` |
| Login RADIUS recusado com a senha certa | Segredo do NAS divergente ou usuário bloqueado | Aba RADIUS → Eventos mostra o motivo |
| "address already in use" ao subir o console | uvicorn antigo ainda rodando | `pkill -f "uvicorn app.main:app"` |

## 5. Reprodução: o que foi validado e o que continua manual

| Validado | Como |
|---|---|
| Testes automatizados em ambiente limpo | `pytest` num clone novo, fora das VMs (216 + 21 testes) |
| Implantação nas VMs | Debian e Ubuntu reais do laboratório, de 01/12 a 08/12/2026 |
| Recuperação do SSH | Ao vivo, 08/12/2026 (Auditoria) |

**Continua manual**, com documentação própria:
- instalação dos pacotes do Debian;
- preparação inicial da zona, do Kea e do FreeRADIUS;
- criação da imagem-base;
- instalação do agente no Windows.

A **criação dos desktops** é automática, pelo console.
