# Paramiko: Python SSH Library

## What is Paramiko?

Paramiko is a pure-Python implementation of the SSHv2 protocol. It lets Python code open SSH connections, run remote commands, transfer files (SFTP), and do anything you'd normally do with a terminal or `scp` — all programmatically, without shelling out to system tools.

It is the library that powers tools like Ansible, Fabric, and many CI/CD systems under the hood.

## What is it for?

| Task | How Paramiko helps |
|---|---|
| Run commands on a remote server | `SSHClient.exec_command("your command")` |
| Upload/download files | `SFTPClient.put()` / `.get()` |
| Automate deployments | Script your entire deploy flow in Python |
| Password or key-based auth | Supports both equally |
| Jump hosts / tunnels | Port forwarding via `Transport` |

## Why use Paramiko instead of other means?

### vs. `sshpass` + shell commands
- **No extra binary needed** — `sshpass` is not available on Windows by default and is often blocked by sysadmins. Paramiko is a pure Python package (`pip install paramiko`).
- **Passwords with special characters** just work — no shell-escaping headaches with characters like `*`, `?`, `$`, `!`.
- **Structured output** — you get stdout/stderr as Python strings, not a raw terminal dump.

### vs. manual SSH sessions
- **Repeatable and scriptable** — run the exact same steps every deploy.
- **Conditional logic** — check return codes, branch on output, retry on failure.
- **No interactive prompts** — no "are you sure?" fingerprint confirmations to deal with.

### vs. Fabric / Ansible
- **Zero overhead** — Paramiko is the raw primitive; Fabric is just a nicer wrapper around it. If you want a one-off script without a heavy framework, Paramiko is enough.

## How it could benefit this project

This project (`FreeRealEstate`) uses Docker Compose on a VPS. Common tasks that Paramiko could automate:

1. **DB sync scripts** — dump local Postgres, SFTP the file to the VPS, restore it remotely, all in one Python script.
2. **Migration runner** — SSH in, `docker compose exec web python manage.py migrate`, capture output, fail loudly on errors.
3. **Deployment pipeline** — `git pull`, `docker compose build`, `docker compose up -d`, `collectstatic` — one script, no manual steps.
4. **Health checks** — SSH in, query the container status or hit an internal endpoint, alert if something is wrong.

## Quick-start example

```python
import paramiko

HOST = "nebularium.space"
USER = "user"
PASSWORD = "your_password"

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(HOST, username=USER, password=PASSWORD)

# Run a command
stdin, stdout, stderr = client.exec_command("docker compose -f ~/Projects/FreeRealEstate/docker-compose.yml ps")
print(stdout.read().decode())

client.close()
```

## File transfer (SFTP) example

```python
import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect("nebularium.space", username="user", password="your_password")

sftp = client.open_sftp()
sftp.put("local_dump.sql", "/tmp/dump.sql")   # upload
sftp.get("/tmp/remote_file.txt", "local.txt") # download
sftp.close()
client.close()
```

## Installation

```bash
pip install paramiko
```

No system packages needed. Works on Windows, macOS, and Linux.
