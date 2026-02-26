# vLLM Chat UI

A local chat web interface for [vLLM](https://github.com/vllm-project/vllm), running `mistralai/Mistral-Small-3.2-24B-Instruct-2506`.

## Requirements

- `python` and `vllm` available in your `$PATH` (activate your conda/virtual env before running)
- GPU with sufficient VRAM (model uses ~92% GPU memory utilization)

## Quick Start

Start both the vLLM server and the web UI in one command:

```bash
bash start_all.sh
```

Then open your browser at **http://localhost:7860**

Logs are written to:
- `startup.log` — startup status
- `vllm_server.log` — vLLM server output
- `webui.log` — web UI output

## Start Services Separately

**vLLM server only** (foreground, useful for debugging):

```bash
bash start_server.sh
```

API available at `http://localhost:8000/v1` (OpenAI-compatible).

**Web UI only** (if vLLM is already running):

```bash
python webui.py
```

## Web UI Features

- Streaming chat with the local model
- Configurable system prompt, temperature, and max tokens via the settings panel (⚙)
- New chat button to clear history

## Auto-start on Container Boot

`start_all.sh` is designed to be called by `docker-compose` on container startup. It waits up to 120 seconds for the vLLM server to become ready before launching the web UI.

If `vllm` is not found in `$PATH`, it exits gracefully with a message in `startup.log`.
