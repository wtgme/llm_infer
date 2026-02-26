#!/bin/bash
# Auto-started by docker-compose on container boot.
# Starts vLLM server + Web UI in the background.

PYTHON=/opt/conda/envs/myenv/bin/python
VLLM=/opt/conda/envs/myenv/bin/vllm
WORKDIR=/home/jovyan/work/llms
MODEL="mistralai/Mistral-Small-3.2-24B-Instruct-2506"

# Guard: skip if env not yet set up (first-time container)
if [ ! -f "$VLLM" ]; then
    echo "[start_all] conda env not found at /home/jovyan/envs/myenv — skipping vLLM startup." \
        > $WORKDIR/startup.log
    echo "[start_all] Run: conda create --prefix /home/jovyan/envs/myenv --clone /opt/conda/envs/myenv" \
        >> $WORKDIR/startup.log
    exit 0
fi

# 1. vLLM server
echo "[1/2] Starting vLLM server..." > $WORKDIR/startup.log
nohup $VLLM serve "$MODEL" \
    --port 8000 \
    --host 0.0.0.0 \
    --tokenizer_mode mistral \
    --config_format mistral \
    --load_format mistral \
    --max-model-len 32768 \
    --gpu-memory-utilization 0.92 \
    > $WORKDIR/vllm_server.log 2>&1 &
echo "  vLLM PID: $!" >> $WORKDIR/startup.log

# 2. Wait for vLLM to be ready (max 120s)
for i in $(seq 1 60); do
    if curl -s http://localhost:8000/v1/models > /dev/null 2>&1; then
        echo "  vLLM ready after $((i*2))s" >> $WORKDIR/startup.log
        break
    fi
    sleep 2
done

# 3. Web UI
echo "[2/2] Starting Web UI..." >> $WORKDIR/startup.log
nohup $PYTHON $WORKDIR/webui.py \
    > $WORKDIR/webui.log 2>&1 &
echo "  WebUI PID: $!" >> $WORKDIR/startup.log
echo "Done." >> $WORKDIR/startup.log
