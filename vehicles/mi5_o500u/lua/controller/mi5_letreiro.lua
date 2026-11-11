-- This Source Code Form is subject to the terms of the bCDDL, v. 1.1.
-- If a copy of the bCDDL was not distributed with this
-- file, You can obtain one at http://beamng.com/bCDDL-1.1.txt

-- Mobitec LED destination signs of the Millenium V (front and rear) and the ICU402 controller above the driver,
-- like the Capsule's colour route display (CYCJoseph) but in the São Paulo style: amber dots, route number in
-- large digits, destination and "via" messages taking turns.
--  * the lines come from vehicles/mi5_o500u/letreiro/linhas.json; a copy in the user folder
--    (settings/mi5_o500u/linhas.json) wins, so the list can be edited without touching the mod
--  * ICU402 buttons (or the keys) browse the list; OK or 2 s without touching applies it, cancel goes back
--  * the game's bus routes (bus_onRouteChange) show their own number and direction
--  * the signs light with the ignition; the "letreiro" switch turns them off

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1180

local htmlTexture = require("htmlTexture")
local min, max = math.min, math.max

local linesFile = "vehicles/mi5_o500u/letreiro/linhas.json"
local userLinesFile = "settings/mi5_o500u/linhas.json"
local saveFile = "settings/mi5_o500u/letreiro.json"

local lines = {}
local colour = "ambar"
local active = 1
local browse = 1
local browseTimer = 0
local signOn = 1
local gameRoute = nil

local screens = {}
local lastState = nil
local resendTimer = 0
local beepFile, beepNode = nil, nil

local function save()
  jsonWriteFile(saveFile, {linha = active, ligado = signOn}, true)
end

local function loadLines()
  local d = jsonReadFile(userLinesFile) or jsonReadFile(linesFile) or {}
  lines = {}
  for _, l in ipairs(d.linhas or {}) do
    if type(l) == "table" then
      table.insert(lines, {numero = tostring(l.numero or ""), destino = tostring(l.destino or ""), mensagens = l.mensagens or {}})
    end
  end
  if #lines == 0 then
    lines = {{numero = "", destino = "MILLENIUM V", mensagens = {}}}
  end
  colour = d.cor or "ambar"
end

local function beep()
  if beepFile and beepNode then
    sounds.playSoundOnceAtNode(beepFile, beepNode, 0.4, 1.15)
  end
end

local function current()
  if gameRoute then return gameRoute end
  return lines[active] or lines[1]
end

local function apply()
  if browse ~= active or gameRoute then
    active = browse
    gameRoute = nil
    save()
    local l = current()
    guihooks.message("Letreiro: " .. (l.numero ~= "" and (l.numero .. " - ") or "") .. l.destino, 3, "mi5_letreiro")
  end
  browseTimer = 0
end

local function step(d, applyNow)
  beep()
  if browseTimer <= 0 then browse = active end
  browse = (browse - 1 + d) % #lines + 1
  browseTimer = 2
  if applyNow then apply() end
end

local function nextLine(applyNow) step(1, applyNow) end
local function previousLine(applyNow) step(-1, applyNow) end

local function ok()
  beep()
  apply()
end

local function cancel()
  beep()
  browse = active
  browseTimer = 0
end

local function toggleSign()
  beep()
  signOn = 1 - signOn
  guihooks.message("Letreiro: " .. (signOn == 1 and "ligado" or "desligado"), 3, "mi5_letreiro")
  save()
end

local function push(force)
  local l = current()
  local powered = (electrics.values.ignitionLevel or 0) >= 1
  local lit = powered and signOn == 1
  local b = lines[browse] or l
  local state = {
    on = lit and 1 or 0, numero = l.numero, destino = l.destino, mensagens = l.mensagens, cor = colour,
    icu = powered and 1 or 0, menu = browseTimer > 0 and 1 or 0, idx = browseTimer > 0 and browse or active, total = #lines,
    bnumero = b.numero, bdestino = b.destino, jogo = gameRoute and 1 or 0, sinal = signOn
  }
  local key = jsonEncode(state)
  if force or key ~= lastState then
    lastState = key
    for _, s in pairs(screens) do
      htmlTexture.call(s, "update", state)
    end
  end
  electrics.values.mi5_letreiro = lit and 1 or 0
  electrics.values.mi5_linha = l.numero
  electrics.values.mi5_destino = l.destino
end

local function updateGFX(dt)
  -- the pages may still be loading when the first update goes out: send the state again every 2 s
  resendTimer = resendTimer + dt
  if resendTimer >= 2 then
    resendTimer = 0
    lastState = nil
  end
  if browseTimer > 0 then
    browseTimer = browseTimer - dt
    if browseTimer <= 0 then
      apply()
    end
  end
  push(false)
end

local function onGameplayEvent(eventName, eventData)
  if eventName == "bus_onRouteChange" and type(eventData) == "table" then
    local num = eventData.routeID or (gameRoute and gameRoute.numero) or ""
    local dest = eventData.direction or (gameRoute and gameRoute.destino) or ""
    gameRoute = {numero = tostring(num), destino = tostring(dest), mensagens = {}}
    push(true)
  end
end

local function reset()
  browse = active
  browseTimer = 0
  lastState = nil
end

local function init(jbeamData)
  linesFile = jbeamData.arquivoLinhas or linesFile
  loadLines()
  local d = jsonReadFile(saveFile) or {}
  active = clamp(d.linha or 1, 1, #lines)
  signOn = clamp(d.ligado or 1, 0, 1)
  gameRoute = nil
  screens = {}
  local defs = {
    {jbeamData.frenteMaterial, jbeamData.frenteHtml, 1024, 128},
    {jbeamData.trasMaterial, jbeamData.trasHtml, 512, 160},
    {jbeamData.icuMaterial, jbeamData.icuHtml, 256, 92},
  }
  for _, s in ipairs(defs) do
    if s[1] and s[2] then
      htmlTexture.create(s[1], s[2], s[3], s[4], 2, "automatic")
      table.insert(screens, s[1])
    end
  end
  reset()
end

local function initSounds(jbeamData)
  beepFile = jbeamData.somBip
  beepNode = beamstate.nodeNameMap[jbeamData.bipNode or "sp1ll"]
end

M.init = init
M.initSounds = initSounds
M.reset = reset
M.updateGFX = updateGFX
M.onGameplayEvent = onGameplayEvent

M.next = nextLine
M.previous = previousLine
M.ok = ok
M.cancel = cancel
M.toggleSign = toggleSign

return M
