-- This Source Code Form is subject to the terms of the bCDDL, v. 1.1.
-- If a copy of the bCDDL was not distributed with this
-- file, You can obtain one at http://beamng.com/bCDDL-1.1.txt

-- Valeo roof air conditioning of the Millenium V. The idea comes from the Capsule mod by CYCJoseph (A/C power,
-- fan speeds, roof unit and vent sounds, settings saved between sessions); here it is a small system of its own:
--  * cabin temperature: heat through the body and the open doors, sun, passengers and the evaporator. The bus
--    spawns heat-soaked (outside + 6 C), so the A/C has a pull-down to do.
--  * Valeo panel: setpoint 17-27 C, fan AUTO/1-4, "Gelar" (compressor) and recirculation.
--  * the compressor clutch cycles on a thermostat with minimum on/off times; while engaged it loads the engine
--    (extra friction torque) and raises the idle a little. Roof unit sound outside, airflow in the cabin.
--  * the Valeo display (HTML texture) and the electrics read by the dashboard show it all.

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1150

local htmlTexture = require("htmlTexture")
local min, max, abs, floor = math.min, math.max, math.abs, math.floor

local saveFile = "settings/mi5_o500u/arcondicionado.json"

-- panel settings (saved)
local power = 1
local fanMode = 0 -- 0 = AUTO, 1..4
local setpoint = 22
local gelar = 1
local recirc = 1

-- thermal model
local capacity = 32000       -- W of cooling at full fan and engine speed
local compTorque = 70        -- Nm taken from the crankshaft with the clutch engaged
local cabinCapacity = 650000 -- J/K, air plus seats and trim (shortened so a pull-down takes minutes)
local uaBody = 380           -- W/K through roof, walls and glass
local uaDoors = 2400         -- W/K of air exchange with the doors open
local solarGain = 3200       -- W
local passengerHeat = 75     -- W per passenger (sensible heat)
local passengers = 0
local tCabin = nil
local tOut = 25
local fixedOut = 0           -- tuning: fixed outside temperature (0 = the level's)

-- state
local compOn = false
local compTimer = 0
local fanLevel = 0
local appliedTorque = 0
local acIdleAV = 0
local idleOverwritten = false
local engine = nil
local fanSmoother = nil
local engageSmoother = nil
local unitVolSmoother, ventVolSmoother = nil, nil
local soundTimer = 0

local unitSound, ventSound = nil, nil
local unitNode, ventNode, panelNode = nil, nil, nil
local beepFile, clutchFile = nil, nil
local jbeam = {}

local screenName = nil
local screenTimer = 0
local lastScreen = nil
local resendTimer = 0

local function save()
  jsonWriteFile(saveFile, {power = power, fanMode = fanMode, setpoint = setpoint, gelar = gelar, recirc = recirc}, true)
end

local function load()
  local d = jsonReadFile(saveFile) or {}
  power = clamp(d.power or 1, 0, 1)
  fanMode = clamp(d.fanMode or 0, 0, 4)
  setpoint = clamp(d.setpoint or 22, 17, 27)
  gelar = clamp(d.gelar or 1, 0, 1)
  recirc = clamp(d.recirc or 1, 0, 1)
end

local function hasPower()
  return (electrics.values.ignitionLevel or 0) >= 1
end

local function beep()
  if beepFile and panelNode then
    sounds.playSoundOnceAtNode(beepFile, panelNode, 0.5, 1)
  end
end

local function message(text)
  guihooks.message("Ar-condicionado: " .. text, 3, "mi5_ac")
end

local function fanText(f)
  return f == 0 and "AUTO" or tostring(f)
end

-- every button wakes the panel up, like the real one
local function press()
  if not hasPower() then
    message("ligue a chave")
    return false
  end
  beep()
  if power == 0 then
    power = 1
    message("ligado")
  end
  return true
end

local function toggle()
  if not hasPower() then
    message("ligue a chave")
    return
  end
  beep()
  power = 1 - power
  message(power == 1 and "ligado" or "desligado")
  save()
end

local function fanUp()
  if not press() then return end
  fanMode = min(fanMode + 1, 4)
  message("ventilacao " .. fanText(fanMode))
  save()
end

local function fanDown()
  if not press() then return end
  fanMode = max(fanMode - 1, 0)
  message("ventilacao " .. fanText(fanMode))
  save()
end

local function fanCycle()
  if not press() then return end
  fanMode = (fanMode + 1) % 5
  message("ventilacao " .. fanText(fanMode))
  save()
end

local function tempUp()
  if not press() then return end
  setpoint = min(setpoint + 1, 27)
  message(setpoint .. " C")
  save()
end

local function tempDown()
  if not press() then return end
  setpoint = max(setpoint - 1, 17)
  message(setpoint .. " C")
  save()
end

local function toggleGelar()
  if not press() then return end
  gelar = 1 - gelar
  message(gelar == 1 and "gelar ligado (compressor)" or "so ventilacao")
  save()
end

local function toggleRecirc()
  if not press() then return end
  recirc = 1 - recirc
  message(recirc == 1 and "recirculacao" or "ar externo")
  save()
end

local function setEngineLoad(torque)
  if not engine then return end
  engine.friction = engine.friction - appliedTorque + torque
  appliedTorque = torque
  local wantIdle = torque > 0 and acIdleAV > 0
  if wantIdle then
    engine.idleAVOverwrite = acIdleAV
    idleOverwritten = true
  elseif idleOverwritten then
    engine.idleAVOverwrite = 0
    idleOverwritten = false
  end
end

local function updateScreen(dt, on)
  if not screenName then return end
  screenTimer = screenTimer + dt
  if screenTimer < 0.25 then return end
  screenTimer = 0
  resendTimer = resendTimer + 0.25
  if resendTimer >= 2 then
    resendTimer = 0
    lastScreen = nil -- the page may have missed the first update while loading
  end
  local d = {
    on = on and 1 or 0, set = setpoint, cabin = floor(tCabin + 0.5), fan = floor(fanLevel + 0.5), auto = fanMode == 0 and 1 or 0,
    gelar = gelar, comp = compOn and 1 or 0, recirc = recirc, out = floor(tOut + 0.5)
  }
  local key = table.concat({d.on, d.set, d.cabin, d.fan, d.auto, d.gelar, d.comp, d.recirc, d.out}, ",")
  if key ~= lastScreen then
    lastScreen = key
    htmlTexture.call(screenName, "update", d)
  end
end

local function updateGFX(dt)
  local e = electrics.values
  local ign = hasPower()
  local running = (e.engineRunning or 0) > 0.5 and (e.rpm or 0) > 300
  local rpm = e.rpm or 0
  local on = ign and power == 1

  tOut = fixedOut > 0 and fixedOut or clamp(obj:getEnvTemperature() - 273.15, -15, 50)
  if not tCabin then
    tCabin = tOut + 6
  end

  -- blower
  local target = 0
  if on then
    if fanMode == 0 then
      local d = tCabin - setpoint
      target = d > 4 and 4 or (d > 2.5 and 3 or (d > 1 and 2 or 1))
    else
      target = fanMode
    end
  end
  fanLevel = fanSmoother:getUncapped(target, dt)

  -- thermostat with anti short-cycling
  compTimer = compTimer + dt
  local demand = on and gelar == 1 and running and fanLevel > 0.5
  if not demand then
    if compOn then
      compOn = false
      compTimer = 0
    end
  elseif compOn then
    if tCabin < setpoint - 0.5 and compTimer > 8 then
      compOn = false
      compTimer = 0
    end
  elseif tCabin > setpoint + 0.5 and compTimer > 4 then
    compOn = true
    compTimer = 0
    if clutchFile and unitNode then
      sounds.playSoundOnceAtNode(clutchFile, unitNode, 0.8, 1)
    end
  end
  local engage = engageSmoother:getUncapped(compOn and 1 or 0, dt)

  -- heat balance (W)
  local airflow = 0.42 * fanLevel -- m3/s, ~6000 m3/h at speed 4
  local fresh = airflow * (recirc == 1 and 0.06 or 0.25) * 1.2 * 1005
  local ua = uaBody + ((e.dooropen or 0) > 0 and uaDoors or 0) + fresh
  local rpmFactor = clamp(rpm / 1350, 0.45, 1)
  local efficiency = clamp(1 - 0.012 * (tOut - 30), 0.75, 1.1)
  local cooling = capacity * engage * (0.3 + 0.7 * min(fanLevel / 4, 1)) * rpmFactor * efficiency
  cooling = cooling * clamp((tCabin - 6) / 6, 0, 1) -- the evaporator cannot pull the cabin below ~6 C
  local q = ua * (tOut - tCabin) + solarGain + passengers * passengerHeat + 100 - cooling
  tCabin = tCabin + q / cabinCapacity * dt

  -- engine load: more torque when the evaporator works hard (hot cabin)
  local load = running and compTorque * engage * (0.75 + 0.25 * clamp((tCabin - setpoint) / 5, 0, 1)) or 0
  setEngineLoad(load)

  -- sounds
  soundTimer = soundTimer + dt
  if soundTimer >= 0.05 then
    if unitSound then
      local vol = unitVolSmoother:get(compOn and 1 or (fanLevel > 0.2 and 0.22 or 0), soundTimer)
      obj:setVolumePitch(unitSound, vol * 0.9, compOn and (0.92 + 0.12 * rpmFactor) or 0.85)
    end
    if ventSound then
      local vol = ventVolSmoother:get(fanLevel > 0.05 and (0.08 + 0.13 * fanLevel) or 0, soundTimer)
      obj:setVolumePitch(ventSound, vol, 0.82 + 0.08 * fanLevel)
    end
    soundTimer = 0
  end

  e.mi5_ac = on and 1 or 0
  e.mi5_ac_vent = fanLevel
  e.mi5_ac_auto = fanMode == 0 and 1 or 0
  e.mi5_ac_set = setpoint
  e.mi5_ac_gelar = gelar
  e.mi5_ac_comp = compOn and 1 or 0
  e.mi5_ac_recirc = recirc
  e.mi5_temp_cabine = tCabin
  e.mi5_temp_externa = tOut

  updateScreen(dt, on)
end

local function reset()
  compOn = false
  compTimer = 0
  fanLevel = 0
  -- the engine reset restores its jbeam friction and idle, so only forget what was applied
  appliedTorque = 0
  idleOverwritten = false
  if fanSmoother then fanSmoother:reset() end
  if engageSmoother then engageSmoother:reset() end
  lastScreen = nil
  screenTimer = 1
end

local function init(jbeamData)
  jbeam = jbeamData
  capacity = (jbeamData.capacidadeKW or 32) * 1000
  compTorque = jbeamData.torqueCompressor or compTorque
  fixedOut = jbeamData.climaFixo or 0
  engine = powertrain.getDevice(jbeamData.engineName or "mainEngine")
  local rpmToAV = math.pi / 30
  acIdleAV = (jbeamData.marchaLentaAC or 0) * rpmToAV
  if engine and acIdleAV <= (engine.idleAV or 0) then
    acIdleAV = 0
  end
  -- 70 kg each: works for every load part of the rigid and the articulated bus
  local loadMass = 0
  for name, cid in pairs(beamstate.nodeNameMap) do
    if string.find(name, "mi5load", 1, true) then
      loadMass = loadMass + obj:getNodeMass(cid)
    end
  end
  passengers = math.floor(loadMass / 70 + 0.5)
  load()
  tCabin = nil
  fanSmoother = newTemporalSmoothing(1.2, 0.8)
  engageSmoother = newTemporalSmoothing(4, 6)

  screenName = jbeamData.telaMaterial
  if screenName and jbeamData.telaHtml then
    htmlTexture.create(screenName, jbeamData.telaHtml, 256, 102, 2, "automatic")
  else
    screenName = nil
  end
  reset()
end

local function initSounds(jbeamData)
  unitNode = beamstate.nodeNameMap[jbeamData.unidadeNode or "tt9l"]
  ventNode = beamstate.nodeNameMap[jbeamData.ventNode or "stc1l"]
  panelNode = beamstate.nodeNameMap[jbeamData.painelNode or "tt1l"]
  beepFile = jbeamData.somBip
  clutchFile = jbeamData.somEmbreagem
  if unitNode and jbeamData.somUnidade then
    unitSound = obj:createSFXSource(jbeamData.somUnidade, "AudioDefaultLoop3D", "mi5_ac_unidade", unitNode)
  end
  if ventNode and jbeamData.somVent then
    ventSound = obj:createSFXSource(jbeamData.somVent, "AudioCloseLoop3D", "mi5_ac_ventilacao", ventNode)
  end
  for _, s in ipairs({unitSound, ventSound}) do
    obj:setVolumePitch(s, 0, 1)
  end
  unitVolSmoother = newTemporalSmoothingNonLinear(2.5)
  ventVolSmoother = newTemporalSmoothingNonLinear(2.5)
end

M.init = init
M.initSounds = initSounds
M.reset = reset
M.updateGFX = updateGFX

M.toggle = toggle
M.fanUp = fanUp
M.fanDown = fanDown
M.fanCycle = fanCycle
M.tempUp = tempUp
M.tempDown = tempDown
M.toggleGelar = toggleGelar
M.toggleRecirc = toggleRecirc

return M
