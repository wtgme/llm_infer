#!/bin/bash
# Start vLLM OpenAI-compatible server with Mistral-Small-3.2-24B-Instruct-2506

MODEL="mistralai/Mistral-Small-3.2-24B-Instruct-2506"
PORT=8000

echo "Starting vLLM server with model: $MODEL"
echo "API will be available at: http://localhost:$PORT/v1"
echo ""

/opt/conda/envs/myenv/bin/vllm serve "$MODEL" \
    --port $PORT \
    --host 0.0.0.0 \
    --tokenizer_mode mistral \
    --config_format mistral \
    --load_format mistral \
    --max-model-len 32768 \
    --gpu-memory-utilization 0.92
