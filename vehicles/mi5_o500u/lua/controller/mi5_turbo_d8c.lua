-- This Source Code Form is subject to the terms of the bCDDL, v. 1.1.
-- If a copy of the bCDDL was not distributed with this
-- file, You can obtain one at http://beamng.com/bCDDL-1.1.txt

-- Whistles of the Volvo D8C (B250RLE config). Two sources play the same loop
-- sounds/b250rle/turbo_assobio.ogg (tools/gen_b250rle_turbo.py, whistle at 4.4 kHz at pitch 1)
-- at the engine:
--   * idle whine: pitch follows the engine rpm and it only sounds near idle, fading out as
--     the rpm rises (at idle it sounds like the gearbox whine of the real bus);
--   * turbo: pitch follows the turbine speed (spool; the game's turbine has its own inertia,
--     so it spools up on throttle, holds on the wastegate and whistles down on lift), and the
--     volume follows the spool and the throttle.
-- The game's engine events are muffled differently inside and outside the bus, a plain sound
-- source is not; so with the camera outside the bus box both drop to outsideVolume. Inside the
-- cabin the turbo uses turboCabinVolume instead: on the real bus the cabin muffles it a lot.

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1060

local min, max = math.min, math.max

local idleSound, turboSound = nil, nil
local soundFile = nil
local soundNodeName = "en4l"
local outsideVolume = 0.4
local idleRPM = 650

local idleWhineVolume = 0.013
local idleWhinePitch = 0.7     -- pitch at 1000 rpm (x (rpm/1000)^0.7): ~2.2 kHz at 600 rpm
local idleWhineFadeStart = 100 -- rpm above idle where it starts fading
local idleWhineFadeRange = 300 -- rpm over which it fades out

local turboVolume = 0.25
local turboPitch = 1.0         -- pitch at full spool (4.4 kHz)
local fullSpoolRatio = 0.25    -- turbine speed / max turbine speed (electrics) at full boost
local turboCabinVolume = 1     -- turbo volume with the camera inside the bus

local boxMin, boxMax = nil, nil -- bus box in its own axes (right, forward, up), from the nodes
local insideSmoother = nil
local spoolSmoother = nil
local loadSmoother = nil
local rpmSmoother = nil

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
  if not idleSound then
    return
  end
  local inside = insideSmoother:get(cameraInside(), dt)
  local e = electrics.values
  local rpm = rpmSmoother:get(max(e.rpm or 0, 0), dt)
  local spool = spoolSmoother:get(clamp((e.turboRpmRatio or 0) / 580 / fullSpoolRatio, 0, 1.2), dt)
  local load = loadSmoother:get(clamp(e.throttle or 0, 0, 1), dt)
  local running = min(rpm / idleRPM, 1)
  local where = (outsideVolume + (1 - outsideVolume) * inside) * running * running
  local whereTurbo = (outsideVolume + (turboCabinVolume - outsideVolume) * inside) * running * running

  local fade = clamp((rpm - idleRPM - idleWhineFadeStart) / idleWhineFadeRange, 0, 1)
  local idleGate = 1 - fade * fade * (3 - 2 * fade)
  obj:setVolumePitch(idleSound, idleWhineVolume * idleGate * where, max(idleWhinePitch * (max(rpm, 1) / 1000) ^ 0.7, 0.05))

  obj:setVolumePitch(turboSound, turboVolume * spool * spool * (0.6 + 0.4 * load) * whereTurbo, max(turboPitch * spool, 0.05))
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
  outsideVolume = jbeamData.outsideVolume or outsideVolume
  idleWhineVolume = (jbeamData.idleWhineVolume or idleWhineVolume) * (jbeamData.idleWhinePercent or 100) / 100
  idleWhinePitch = jbeamData.idleWhinePitch or idleWhinePitch
  idleWhineFadeStart = jbeamData.idleWhineFadeStart or idleWhineFadeStart
  idleWhineFadeRange = max(jbeamData.idleWhineFadeRange or idleWhineFadeRange, 1)
  turboVolume = (jbeamData.turboVolume or turboVolume) * (jbeamData.turboPercent or 100) / 100
  turboPitch = jbeamData.turboPitch or turboPitch
  fullSpoolRatio = jbeamData.fullSpoolRatio or fullSpoolRatio
  turboCabinVolume = jbeamData.turboCabinVolume or turboCabinVolume

  local engine = powertrain.getDevice("mainEngine")
  if engine then
    idleRPM = max(engine.idleRPM or idleRPM, 1)
  end

  spoolSmoother = newTemporalSmoothingNonLinear(8, 8)
  loadSmoother = newTemporalSmoothingNonLinear(3, 2)
  rpmSmoother = newTemporalSmoothingNonLinear(15, 25)
  insideSmoother = newTemporalSmoothing(4, 4)
  reset()
end

local function initSounds()
  if not soundFile then
    return
  end
  local node = beamstate.nodeNameMap[soundNodeName]
  if not node then
    log("E", "mi5_turbo_d8c", "Sound node not found: " .. tostring(soundNodeName))
    return
  end
  idleSound = obj:createSFXSource(soundFile, "AudioDefaultLoop3D", "idleWhineD8C", node)
  turboSound = obj:createSFXSource(soundFile, "AudioDefaultLoop3D", "turboD8C", node)
  if not idleSound or not turboSound then
    log("E", "mi5_turbo_d8c", "Could not load " .. tostring(soundFile))
    idleSound, turboSound = nil, nil
    return
  end
  obj:setVolumePitch(idleSound, 0, 1)
  obj:setVolumePitch(turboSound, 0, 1)
end

M.init = init
M.initSounds = initSounds
M.reset = reset
M.updateGFX = updateGFX

return M
