#!/bin/bash
# Teste de som no jogo (24-25/10/2026): faz o spawn de uma config, liga o motor e grava SO o
# audio da instancia de teste do BeamNG enquanto o onibus faz o percurso do mi5som.lua.
# Depois: metrics.py (nivel A, "estouro" = modulacao na frequencia de combustao, ordens) e
# turbo.py (assobio: tom, nivel em relacao ao total, rotacao e enchimento).
#
# Montagem (userpath curto e real, porta propria):
#   C:\tmp\bmsom\current\mods\unpacked\mi_v2\vehicles\mi5_o500u   copia do veiculo
#   C:\tmp\bmsom\current\mods\unpacked\mi5mcp\scripts\mi5mcp\modScript.lua   extensions.load('mcp_server')
#   C:\tmp\bmsom\current\mods\unpacked\mi5mcp\lua\vehicle\extensions\mi5som.lua
#   C:\tmp\bmsom\current\settings\settings.json com "AudioMuteOnWindowLoseFocus": false
#     (sem isso a instancia fica muda quando o jogo do usuario esta na frente)
#   BeamNG.drive.exe -userpath C:\tmp\bmsom -mcpport 29316, carregar o smallgrid, set_ui_state play
#   cap.exe: csc.exe -platform:x64 -out:cap.exe cap.cs   (.NET Framework 4, ja vem no Windows)
#
# uso: run.sh <nome> <config.pc> <camera: driver|orbit> <percurso: curto|longo> <segundos> <pid>
#   <pid> = BeamNG.drive.exe da instancia de teste (a captura inclui os processos filhos)
CAP=${CAP:-./cap.exe}
OUT=${OUT:-.}
PORT=${PORT:-29316}
USERCUR=${USERCUR:-/c/tmp/bmsom/current}

mcp() {
  curl -s -m 60 -X POST "http://127.0.0.1:$PORT/mcp" -H 'Content-Type: application/json' \
    -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"$1\",\"arguments\":$2}}"
}

mcp spawn "{\"model\":\"mi5_o500u\",\"config\":\"vehicles/mi5_o500u/$2\"}" > /dev/null
sleep 8
mcp run_lua_vehicle '{"code":"electrics.setIgnitionLevel(3) return 1"}' >/dev/null; sleep 2
mcp run_lua_vehicle '{"code":"electrics.setIgnitionLevel(2) controller.mainController.setGearboxMode(\"arcade\") input.event(\"parkingbrake\", 1, FILTER_DIRECT) return 1"}' >/dev/null
mcp set_camera "{\"name\":\"$3\"}" >/dev/null; sleep 5
rm -f "$USERCUR/mi5som/$1".*
("$CAP" "$6" "$5" "$OUT/$1.wav" > "$OUT/$1.log" 2>&1 &)
sleep 1
mcp run_lua_vehicle "{\"code\":\"extensions.unload(\\\"mi5som\\\") extensions.load(\\\"mi5som\\\") extensions.mi5som.start(\\\"$1\\\", \\\"$4\\\") return 1\"}" >/dev/null
for i in $(seq 1 60); do [ -f "$USERCUR/mi5som/$1.done" ] && [ -s "$OUT/$1.log" ] && break; sleep 2; done
echo "$1: $(cat "$OUT/$1.log")"
