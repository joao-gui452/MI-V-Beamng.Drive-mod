-- This Source Code Form is subject to the terms of the bCDDL, v. 1.1.
-- If a copy of the bCDDL was not distributed with this
-- file, You can obtain one at http://beamng.com/bCDDL-1.1.txt

-- "Vacuum cleaner" hum of the OM 926 LA (rigid O 500 U): intake/compressor air roar that the
-- real engine has. One loop (sounds/om926/aspirador.ogg, tools/gen_om926_aspirador.py, rotor
-- tone at 420 Hz at pitch 1 + 210 Hz drone + broad air rush up to 3 kHz) played at the engine.
--   pitch  = pitchIdle at idle, rising to pitchFull with a mix of engine rpm and turbine spool
--            (the game's turbine has inertia: it rises after the throttle and whistles down on lift)
--   volume = idleLevel at idle, rising with rpm and spool, a bit more with throttle
-- A plain sound source is not muffled like the engine events, so with the camera outside the
-- bus box it drops to outsideVolume, and inside the cabin to cabinVolume.

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1061

local min, max = math.min, math.max

local snd = nil
local soundFile = nil
local soundNodeName = "en4l"
local volume = 0.05
local idleLevel = 0.45
local throttleBoost = 0.3
local pitchIdle = 0.62
local pitchFull = 1.45
local rpmShare = 0.45           -- rest of the pitch rise comes from the turbine
local fullSpoolRatio = 0.25     -- turbine speed / max turbine speed (electrics) at full boost
local outsideVolume = 0.4
local cabinVolume = 1
local idleRPM, maxRPM = 650, 2400

local boxMin, boxMax = nil, nil
local insideSmoother, spoolSmoother, loadSmoother, rpmSmoother = nil, nil, nil, nil

local function axes()
  local fwd = obj:getDirectionVector()
  local up = obj:getDirectionVectorUp()
  return fwd:cross(up), fwd, up
end

local function computeBox()
  local r, f, u = axes()
  local mn, mx = {1e9, 1e9, 1e9}, {-1e9, -1e9, -1e9}
  for _, n in pairs(v.data.nodes) do
    local p = obj:getNodePosition(n.cid)
    local l = {p:dot(r), p:dot(f), p:dot(u)}
    for i = 1, 3 do
      mn[i], mx[i] = min(mn[i], l[i]), max(mx[i], l[i])
    end
  end
  boxMin, boxMax = mn, mx
end

local function cameraInside()
  if not boxMin then
    computeBox()
  end
  local d = obj:getCameraPosition() - obj:getPosition()
  local r, f, u = axes()
  local l = {d:dot(r), d:dot(f), d:dot(u)}
  for i = 1, 3 do
    if l[i] < boxMin[i] + 0.15 or l[i] > boxMax[i] - 0.15 then
      return 0
    end
  end
  return 1
end

local function updateGFX(dt)
  if not snd then
    return
  end
  local inside = insideSmoother:get(cameraInside(), dt)
  local e = electrics.values
  local rpm = rpmSmoother:get(max(e.rpm or 0, 0), dt)
  local spool = spoolSmoother:get(clamp((e.turboRpmRatio or 0) / 580 / fullSpoolRatio, 0, 1.2), dt)
  local load = loadSmoother:get(clamp(e.throttle or 0, 0, 1), dt)
  local running = min(rpm / idleRPM, 1)
  local flow = clamp((rpm - idleRPM) / (maxRPM - idleRPM), 0, 1.1)
  local s = min(spool, 1.1)

  local where = (outsideVolume + (cabinVolume - outsideVolume) * inside) * running * running
  local level = (idleLevel + (1 - idleLevel) * (0.5 * flow + 0.5 * s)) * (1 + throttleBoost * load)
  local mix = rpmShare * flow + (1 - rpmShare) * s
  local pitch = (pitchIdle + (pitchFull - pitchIdle) * mix) * max(running, 0.1)
  obj:setVolumePitch(snd, volume * level * where, max(pitch, 0.05))
end

local function reset()
  boxMin, boxMax = nil, nil
  if spoolSmoother then
    spoolSmoother:reset()
    loadSmoother:reset()
    rpmSmoother:reset()
    insideSmoother:reset()
  end
end

local function init(jbeamData)
  soundFile = jbeamData.soundFile
  soundNodeName = jbeamData.soundNode or soundNodeName
  volume = (jbeamData.volume or volume) * (jbeamData.percent or 100) / 100
  idleLevel = jbeamData.idleLevel or idleLevel
  throttleBoost = jbeamData.throttleBoost or throttleBoost
  pitchIdle = jbeamData.pitchIdle or pitchIdle
  pitchFull = jbeamData.pitchFull or pitchFull
  rpmShare = jbeamData.rpmShare or rpmShare
  fullSpoolRatio = jbeamData.fullSpoolRatio or fullSpoolRatio
  outsideVolume = jbeamData.outsideVolume or outsideVolume
  cabinVolume = jbeamData.cabinVolume or cabinVolume

  local engine = powertrain.getDevice("mainEngine")
  if engine then
    idleRPM = max(engine.idleRPM or idleRPM, 1)
    maxRPM = max(engine.maxRPM or maxRPM, idleRPM + 100)
  end

  spoolSmoother = newTemporalSmoothingNonLinear(8, 6)
  loadSmoother = newTemporalSmoothingNonLinear(3, 2)
  rpmSmoother = newTemporalSmoothingNonLinear(15, 20)
  insideSmoother = newTemporalSmoothing(4, 4)
  reset()
end

local function initSounds()
  if not soundFile then
    return
  end
  local node = beamstate.nodeNameMap[soundNodeName]
  if not node then
    log("E", "mi5_aspirador", "Sound node not found: " .. tostring(soundNodeName))
    return
  end
  snd = obj:createSFXSource(soundFile, "AudioDefaultLoop3D", "aspiradorOM926", node)
  if not snd then
    log("E", "mi5_aspirador", "Could not load " .. tostring(soundFile))
    return
  end
  obj:setVolumePitch(snd, 0, 1)
end

M.init = init
M.initSounds = initSounds
M.reset = reset
M.updateGFX = updateGFX

return M
