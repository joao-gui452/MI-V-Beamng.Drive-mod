-- This Source Code Form is subject to the terms of the bCDDL, v. 1.1.
-- If a copy of the bCDDL was not distributed with this
-- file, You can obtain one at http://beamng.com/bCDDL-1.1.txt

-- Cabin systems of the Millenium V, in the spirit of the Capsule mod by CYCJoseph (interior lights,
-- driver comfort), built on the switches and lamps that already exist in the OMSI model:
--  * saloon lights in three circuits (front, middle, rear) with the fluorescent flicker at switch-on, plus the
--    driver lamp; the lamps over the doors light up while the doors are open
--  * (the stop request - bell, PARADA SOLICITADA strips, random passenger rings - was removed on 2026-10-17)
--  * driver fan with its blade spinning up and down
--  * door-closing buzzer, multiplex LEDs and an optional speed limiter (tuning)
--  * the on-board monitor (the NX6000 over the dash) and the multiplex keypad LCD show route, clock, doors, air,
--    battery and messages from the "central"
--  * radial menu entries for the new systems

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1170

local htmlTexture = require("htmlTexture")
local min, max, abs, floor, random = math.min, math.max, math.abs, math.floor, math.random

local circuits = {0, 0, 0}
local flicker = {0, 0, 0}
local flickerTick = 0
local driverLight = 0

local fanState = 0
local fanSpeed = 0 -- deg/s
local fanAngle = 0
local fanSpeeds = {[0] = 0, [1] = 1150, [2] = 1750}
local fanSound = nil
local fanNode = nil

local lastDoorLever = 0
local lastDoorLeverL = 0
local limitKmh = 0

local doorBeepFile, doorNodes, doorNodesL = nil, {}, {}
local clickNode = nil
local clickSound = "event:>Vehicle>Interior>Light>BRDM2_On"

local hasRegisteredQuickAccess = false

local screens = {}
local screenTimer = 0
local messages = {
  "BOA VIAGEM", "RESPEITE O LIMITE DE VELOCIDADE", "NAO ABRA AS PORTAS COM O ONIBUS EM MOVIMENTO",
  "ATENCAO AO EMBARQUE DE CADEIRANTES", "CONFIRA O ITINERARIO NO LETREIRO", "MANTENHA O AR-CONDICIONADO LIGADO COM AS JANELAS FECHADAS"
}
local messageIdx = 1
local messageTimer = 0

local function hasPower()
  return (electrics.values.ignitionLevel or 0) >= 1
end

local function click()
  if clickNode then
    sounds.playSoundOnceAtNode(clickSound, clickNode, 0.7, 1)
  end
end

local function message(text, ttl)
  guihooks.message(text, ttl or 3, "mi5_cabine")
end

-- saloon lights ---------------------------------------------------------------------------------------------
local function setCircuit(i, on)
  if on and circuits[i] == 0 then
    flicker[i] = 0.35 + random() * 0.3
  end
  circuits[i] = on and 1 or 0
end

local function toggleCircuit(i)
  click()
  if not hasPower() then
    message("Luz do salao: ligue a chave")
    return
  end
  setCircuit(i, circuits[i] == 0)
  local names = {"frente", "meio", "fundo"}
  message("Luz do salao (" .. names[i] .. "): " .. (circuits[i] == 1 and "acesa" or "apagada"))
end

local function toggleSaloon()
  click()
  if not hasPower() then
    message("Luz do salao: ligue a chave")
    return
  end
  local anyOn = circuits[1] + circuits[2] + circuits[3] > 0
  for i = 1, 3 do
    setCircuit(i, not anyOn)
  end
  message("Luz do salao: " .. (anyOn and "apagada" or "acesa"))
end

local function toggleDriverLight()
  click()
  driverLight = 1 - driverLight
  message("Luz do motorista: " .. (driverLight == 1 and "acesa" or "apagada"))
end

-- driver fan --------------------------------------------------------------------------------------------------
local function cycleFan()
  click()
  if not hasPower() then
    message("Ventilador: ligue a chave")
    return
  end
  fanState = (fanState + 1) % 3
  message("Ventilador do motorista: " .. ({[0] = "desligado", [1] = "velocidade 1", [2] = "velocidade 2"})[fanState])
end

-- radial menu ---------------------------------------------------------------------------------------------------
local function call(name, fn, ...)
  local c = controller.getController(name)
  if c and c[fn] then
    c[fn](...)
  end
end

local function registerQuickAccess()
  if hasRegisteredQuickAccess or core_quickAccess == nil then return end
  core_quickAccess.addEntry({
    level = "/root/playerVehicle/vehicleFeatures/",
    generator = function(entries)
      local e = electrics.values
      local items = {
        {title = "Ar-condicionado", icon = "snowflake", id = "mi5_ac", on = (e.mi5_ac or 0) > 0, act = function() call("mi5_arcondicionado", "toggle") end},
        {title = "Luz do salao", icon = "techLightBulbOutline01", id = "mi5_salao", on = circuits[1] + circuits[2] + circuits[3] > 0, act = toggleSaloon},
        {title = "Limpador", icon = "droplet", id = "mi5_limpador", on = (e.mi5_limpador_modo or 0) > 0, act = function() call("mi5_limpadores", "cycle") end},
        {title = "Ventilador", icon = "airPuffRight1", id = "mi5_ventilador", on = fanState > 0, act = cycleFan},
        {title = "Proxima linha", icon = "bus", id = "mi5_linha", on = false, act = function() call("mi5_letreiro", "next", true) end},
      }
      for _, it in ipairs(items) do
        local entry = {title = it.title, icon = it.icon, uniqueID = it.id, onSelect = function() it.act() return {"reload"} end}
        if it.on then entry.color = "#ff6600" end
        table.insert(entries, entry)
      end
    end
  })
  hasRegisteredQuickAccess = true
end

-- on-board monitor and multiplex LCD ---------------------------------------------------------------------------
local function clock()
  local ok, s = pcall(os.date, "%H:%M")
  return ok and s or ""
end

local function updateScreens(dt)
  if #screens == 0 then return end
  messageTimer = messageTimer + dt
  if messageTimer >= 12 then
    messageTimer = 0
    messageIdx = messageIdx % #messages + 1
  end
  screenTimer = screenTimer + dt
  if screenTimer < 0.5 then return end
  screenTimer = 0
  local e = electrics.values
  local ign = e.ignitionLevel or 0
  local running = (e.engineRunning or 0) > 0.5
  local d = {
    on = ign >= 1 and 1 or 0, clock = clock(), linha = e.mi5_linha or "", destino = e.mi5_destino or "",
    speed = floor((e.wheelspeed or 0) * 3.6 + 0.5), limit = e.mi5_limitador or 0, doors = e.dooropen or 0,
    kneel = e.kneel or 0, air = (e.airpressure or 0) / 100, fuel = floor((e.fuel or 0) * 100 + 0.5),
    battery = running and 27.8 or (ign >= 1 and 24.9 or 25.3), tCab = e.mi5_temp_cabine, tOut = e.mi5_temp_externa,
    ac = e.mi5_ac or 0, msg = messages[messageIdx], salao = circuits[1] + circuits[2] + circuits[3], fan = fanState, difLock = e.mi5_trava_dif or 0
  }
  for _, s in ipairs(screens) do
    htmlTexture.call(s, "update", d)
  end
end

-- update --------------------------------------------------------------------------------------------------------
local function updateGFX(dt)
  local e = electrics.values
  local power = hasPower()
  local wheelspeed = e.wheelspeed or 0

  -- lights (the flicker of the tubes is re-rolled every 50 ms)
  flickerTick = flickerTick + dt
  local reroll = flickerTick >= 0.05
  if reroll then flickerTick = 0 end
  local interior = 0
  for i = 1, 3 do
    local on = power and circuits[i] == 1
    if on and flicker[i] > 0 then
      flicker[i] = flicker[i] - dt
      if reroll then
        e["mi5_salao" .. i] = random() > 0.45 and 1 or 0
      end
    else
      e["mi5_salao" .. i] = on and 1 or 0
    end
    interior = max(interior, e["mi5_salao" .. i] or 0)
  end
  e.interior = interior
  e.mi5_luz_motorista = (power and driverLight == 1) and 1 or 0
  local doorOpen = (e.dooropen or 0) > 0
  e.mi5_luz_porta = (power and doorOpen) and 1 or 0
  e.mi5_led_desemb = (power and doorOpen) and 1 or 0

  -- door-closing buzzer: the door lever starts falling from fully open (right doors: doorLever, left BRT doors: doorLeverL)
  local lever = e.doorLever or 0
  if doorBeepFile and lastDoorLever >= 0.99 and lever < lastDoorLever and power then
    for _, n in ipairs(doorNodes) do
      sounds.playSoundOnceAtNode(doorBeepFile, n, 0.8, 1)
    end
  end
  lastDoorLever = lever
  local leverL = e.doorLeverL or 0
  if doorBeepFile and lastDoorLeverL >= 0.99 and leverL < lastDoorLeverL and power then
    for _, n in ipairs(doorNodesL) do
      sounds.playSoundOnceAtNode(doorBeepFile, n, 0.8, 1)
    end
  end
  lastDoorLeverL = leverL

  -- driver fan
  local target = power and fanSpeeds[fanState] or 0
  local accel = target > fanSpeed and 900 or 500
  if fanSpeed < target then
    fanSpeed = min(fanSpeed + accel * dt, target)
  else
    fanSpeed = max(fanSpeed - accel * dt, target)
  end
  fanAngle = (fanAngle + fanSpeed * dt) % 360
  e.mi5_ventilador = fanState
  e.mi5_ventilador_ang = fanAngle
  if fanSound then
    local u = fanSpeed / fanSpeeds[2]
    obj:setVolumePitch(fanSound, 0.35 * u, 0.55 + 0.45 * u)
  end

  -- speed limiter
  if limitKmh > 0 then
    local excess = wheelspeed * 3.6 - limitKmh
    if excess > -2 then
      e.throttle = (e.throttle or 0) * clamp(-excess / 2, 0, 1)
    end
    e.mi5_limitador = limitKmh
  else
    e.mi5_limitador = 0
  end

  updateScreens(dt)
end

local function reset()
  fanSpeed = 0
  lastDoorLever = 0
  lastDoorLeverL = 0
  for i = 1, 3 do flicker[i] = 0 end
end

local function init(jbeamData)
  limitKmh = jbeamData.limitadorKmh or 0
  circuits = {0, 0, 0}
  driverLight = 0
  fanState = 0
  fanAngle = 0
  screens = {}
  for _, s in ipairs({{jbeamData.monitorMaterial, jbeamData.monitorHtml, 320, 204}, {jbeamData.multiplexMaterial, jbeamData.multiplexHtml, 256, 95}}) do
    if s[1] and s[2] then
      htmlTexture.create(s[1], s[2], s[3], s[4], 2, "automatic")
      table.insert(screens, s[1])
    end
  end
  reset()
  registerQuickAccess()
end

local function initSounds(jbeamData)
  doorBeepFile = jbeamData.bipPorta
  doorNodes = {}
  for _, n in ipairs(jbeamData.portaNodes or {}) do
    local id = beamstate.nodeNameMap[n]
    if id then table.insert(doorNodes, id) end
  end
  doorNodesL = {}
  for _, n in ipairs(jbeamData.portaNodesL or {}) do
    local id = beamstate.nodeNameMap[n]
    if id then table.insert(doorNodesL, id) end
  end
  clickNode = beamstate.nodeNameMap[jbeamData.cliqueNode or "gp1r"]
  fanNode = beamstate.nodeNameMap[jbeamData.ventiladorNode or "sp1ll"]
  if fanNode and jbeamData.somVentilador then
    fanSound = obj:createSFXSource(jbeamData.somVentilador, "AudioClosestLoop3D", "mi5_ventilador", fanNode)
    if fanSound then obj:setVolumePitch(fanSound, 0, 1) end
  end
end

M.init = init
M.initSounds = initSounds
M.reset = reset
M.updateGFX = updateGFX

M.toggleSaloon = toggleSaloon
M.toggleCircuit = toggleCircuit
M.toggleDriverLight = toggleDriverLight
M.cycleFan = cycleFan

return M
