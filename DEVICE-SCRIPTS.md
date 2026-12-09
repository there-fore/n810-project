# Device scripts

Copies of the scripts and configs installed on the N810 and onode on 2026-10-21. The live copies are on the devices; these are here so they can be reinstalled.

## N810 (`n810/`)

| File | Installed at | What it does |
|---|---|---|
| `ask` | `/home/user/ask`, linked from `/usr/bin/ask` | Sends a question to `n810-ask` on onode over `ssh onode2`. Plain text, about 30 s. |
| `agent` | `/home/user/agent`, linked from `/usr/bin/agent` | Sends a task to `n810-agent` on onode. Uses OpenCode with tools; several minutes. |

Install as root on the N810, then `chown user:users` and `chmod 755` both files.

## onode (`onode/`)

| File | Installed at | What it does |
|---|---|---|
| `n810-ask` | `/usr/local/bin/n810-ask` (755) | Reads a question on stdin and streams a plain-text answer from Ollama (`gemma4:e4b`). Includes a short N810 spec sheet. |
| `n810-agent` | `/usr/local/bin/n810-agent` (755) | Reads a task on stdin and runs `opencode run` in `~/work`. |
| `ollama-warmup.service` | `/etc/systemd/system/ollama-warmup.service` | Loads `gemma4:e4b` every time Ollama starts. `sudo systemctl daemon-reload && sudo systemctl enable ollama-warmup` |
| `needrestart-ollama.conf` | `/etc/needrestart/conf.d/ollama.conf` | Stops automatic updates from restarting Ollama. |
| `n810-opencode.jsonc` | `/home/n810/.config/opencode/opencode.jsonc` (owner `n810`) | Local Ollama provider for OpenCode, with 15-minute timeouts. |

These files must keep LF line endings (`.gitattributes` enforces this). If you edit them on Windows, strip `\r` before copying them to a device.
