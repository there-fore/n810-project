#!/bin/bash
# Runs the llamatalk servers on onode for llamatalk.service (systemd), all on
# 127.0.0.1 only:
#   8091 speech recognition (Qwen3-ASR)   8092 language model (Gemma 4 E2B)   8093 speech (Pocket TTS)
# Stays in the foreground. If any server stops, this exits with an error and
# systemd restarts all three (Restart=on-failure). Logs in ~/llamatalk/logs.
# Installed as /home/ubuntu/llamatalk/run.sh (copy in n810-project/onode/llamatalk).
B=$HOME/llamatalk/dist/llamatalk/bin
M=$($HOME/llamatalk/dist/llamatalk/models.sh path) || { echo "no models directory" >&2; exit 1; }
L=$HOME/llamatalk/logs
mkdir -p "$L"

"$B/llama-server" -m "$M/Qwen3-ASR-0.6B-Q8_0.gguf" --mmproj "$M/mmproj-Qwen3-ASR-0.6B-Q8_0.gguf" \
  -t 4 -c 4096 -np 1 --cache-ram 0 --host 127.0.0.1 --port 8091 > "$L/asr.log" 2>&1 < /dev/null &
"$B/llama-server" -m "$M/gemma-4-E2B_q4_0-it.gguf" \
  -t 4 -fa on -c 8192 -np 1 --jinja -rea off --cache-ram 0 --host 127.0.0.1 --port 8092 > "$L/llm.log" 2>&1 < /dev/null &
PT_THREADS=2 "$B/tts-server" --model "$M/pocket-tts-english_2026-09-Q8_0.gguf" \
  --voices "$M/pocket-tts-english_2026-09-voices.gguf" --voice alba \
  --host 127.0.0.1 --port 8093 > "$L/tts.log" 2>&1 < /dev/null &
echo "llamatalk started: $(jobs -p | tr '\n' ' ')"

wait -n
echo "a llamatalk server stopped (exit $?); systemd restarts them all" >&2
exit 1
