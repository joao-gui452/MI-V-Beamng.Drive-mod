-- This Source Code Form is subject to the terms of the bCDDL, v. 1.1.
-- If a copy of the bCDDL was not distributed with this
-- file, You can obtain one at http://beamng.com/bCDDL-1.1.txt

-- Secondary hydrodynamic retarder (ZF EcoLife style) on the gearbox output.
-- Based on capsule_retarder.lua from the Capsule mod by CYCJoseph: 5 stages, lever
-- input, automatic brake-pedal mode and the same retarder sound behaviour.

local M = {}
M.type = "auxilliary"
M.defaultOrder = 1050

local min, max, abs, ceil = math.min, math.max, math.abs, math.ceil

local stageCount = 5
local retarderDevice = nil
local baseFriction = 0
local maxTorque = 3000
local maxPower = 350000
local fullTorqueAV = 1
local minWheelspeed = 0.8
local brakePedalRange = 0.3
local outputAVPerWheelspeed = 1

local autoMode = true
local leverStage = 0
local stage = 0
local leverInput = 0
local leverTimer = 0
local appliedTorque = 0
local torqueSmoother = nil

local sound = nil
local soundNodeName = "tra1"
local soundFile = nil
local soundTimer = 0
local volumeSmoother = nil
local pitchSmoother = nil

local function showStage()
  guihooks.message("Retarder: " .. (leverStage > 0 and ("estagio " .. leverStage .. "/" .. stageCount) or "desligado"), 2, "mi5_retarder")
end

local function setLeverStage(s)
  s = clamp(s, 0, stageCount)
  if s ~= leverStage then
    leverStage = s
    showStage()
  end
end

local function retarderUp()
  setLeverStage(leverStage + 1)
end

local function retarderDown()
  setLeverStage(leverStage - 1)
end

local function retarderMax()
  setLeverStage(stageCount)
end

local function retarderOff()
  setLeverStage(0)
end

-- Held keys keep stepping every 0.25 s; a fresh press steps immediately.
local function retarderInput(value)
  leverInput = value or 0
  if leverInput == 0 then
    leverTimer = 0.25
  end
end

local function toggleMode()
  autoMode = not autoMode
  electrics.values.retardermode = autoMode and 1 or 0
  guihooks.message("Retarder: modo " .. (autoMode and "automatico (pedal de freio + alavanca)" or "manual (so alavanca)"), 4, "mi5_retarder")
end

local function isAbsActive()
  local a = electrics.values.absActive
  return a == true or (type(a) == "number" and a > 0)
end

local function updateSound(dt, wheelspeed)
  soundTimer = soundTimer + dt
  if soundTimer >= 0.05 then
    local speedCoef = min(wheelspeed / 16, 1)
    local pitch = pitchSmoother:get(speedCoef * min(stage, 1), soundTimer)
    local volume = volumeSmoother:get(speedCoef * stage / 2.5, soundTimer)
    obj:setVolumePitch(sound, volume, pitch)
    soundTimer = 0
  end
end

local function updateGFX(dt)
  if not retarderDevice then
    return
  end

  local e = electrics.values
  local wheelspeed = e.wheelspeed or 0

  if leverInput ~= 0 then
    leverTimer = leverTimer + dt
    if leverTimer >= 0.25 then
      leverTimer = 0
      if leverInput > 0 then
        retarderUp()
      else
        retarderDown()
      end
    end
  end

  -- Like the Capsule: accelerating or stopping releases the lever
  if (input.throttle or 0) >= 0.1 or wheelspeed < minWheelspeed then
    if leverStage > 0 then
      leverStage = 0
    end
  end

  local pedalStage = 0
  local brake = e.brake or 0
  if autoMode and brake > 0.02 then
    pedalStage = clamp(ceil(min(brake, brakePedalRange) / brakePedalRange * stageCount), 1, stageCount)
  end

  stage = max(leverStage, pedalStage)
  if wheelspeed < minWheelspeed or (input.throttle or 0) >= 0.1 or isAbsActive() then
    stage = 0
  end

  -- Hydrodynamic retarder: torque limited by power at speed and fading out at low speed
  local av = abs(retarderDevice.inputAV or 0)
  local available = min(maxTorque, maxPower / max(av, 1)) * min((av / fullTorqueAV) ^ 2, 1)
  appliedTorque = torqueSmoother:getUncapped(available * stage / stageCount, dt)
  retarderDevice.friction = baseFriction + appliedTorque

  e.retarder = stage
  e.retarderTorque = appliedTorque
  if appliedTorque >= 0.35 * maxTorque then
    e.brakelights = 1
  end

  if sound then
    updateSound(dt, wheelspeed)
  end
end

local function reset()
  leverStage = 0
  stage = 0
  leverInput = 0
  leverTimer = 0.25
  appliedTorque = 0
  soundTimer = 0
  torqueSmoother:reset()
  if retarderDevice then
    retarderDevice.friction = baseFriction
  end
  electrics.values.retarder = 0
  electrics.values.retarderTorque = 0
  electrics.values.retardermode = autoMode and 1 or 0
end

local function init(jbeamData)
  maxTorque = jbeamData.maxTorque or 3000
  maxPower = jbeamData.maxPower or 350000
  brakePedalRange = jbeamData.brakePedalRange or 0.3
  minWheelspeed = (jbeamData.minSpeed or 3) / 3.6
  soundNodeName = jbeamData.soundNode or "tra1"
  soundFile = jbeamData.soundFile

  -- Fills in ~0.6 s, empties in ~0.4 s (second rate applies while moving away from zero)
  torqueSmoother = newTemporalSmoothing(maxTorque / 0.4, maxTorque / 0.6)

  retarderDevice = powertrain.getDevice(jbeamData.retarderDevice or "retarder")
  if not retarderDevice then
    log("E", "mi5_retarder", "Retarder device not found: " .. tostring(jbeamData.retarderDevice or "retarder"))
    return
  end
  baseFriction = retarderDevice.friction or 0

  -- Convert the full-torque speed (km/h) into gearbox output shaft speed
  local finalDrive = 1
  local diff = powertrain.getDevice("differential_R")
  if diff and diff.gearRatio then
    finalDrive = diff.gearRatio
  end
  local wheelRadius = jbeamData.wheelRadius or 0.521
  outputAVPerWheelspeed = finalDrive / wheelRadius
  fullTorqueAV = max((jbeamData.fullTorqueSpeed or 15) / 3.6 * outputAVPerWheelspeed, 1)

  reset()
end

local function initSounds()
  if retarderDevice and soundFile then
    local node = beamstate.nodeNameMap[soundNodeName]
    if node then
      sound = obj:createSFXSource(soundFile, "AudioCloseLoop3D", "retarder", node)
    end
  end
  volumeSmoother = newTemporalSmoothingNonLinear(5)
  pitchSmoother = newTemporalSmoothingNonLinear(5)
end

M.init = init
M.initSounds = initSounds
M.reset = reset
M.updateGFX = updateGFX

M.retarderInput = retarderInput
M.retarderUp = retarderUp
M.retarderDown = retarderDown
M.retarderMax = retarderMax
M.retarderOff = retarderOff
M.toggleMode = toggleMode

return M
