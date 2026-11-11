-- This Source Code Form is subject to the terms of the bCDDL, v. 1.1.
-- If a copy of the bCDDL was not distributed with this
-- file, You can obtain one at http://beamng.com/bCDDL-1.1.txt

-- Pantograph windscreen wipers of the Millenium V, made from the original arms and blades of the model
-- (tools/fix_recursos_cabine.py). Modes follow the Capsule's wipers (CYCJoseph): off, intermittent, low, high,
-- and a hold-to-wipe mist mode.
-- Both arms of a wiper turn about their own hub (props on "mi5_limpador_ang"). The blade does not turn: a
-- pantograph carries it along the arc of the arm tip, so the blade prop is driven here with obj:propUpdate
-- (translation only) and left out of props.lua. Prop translations are applied in the idRef/idX/idY frame, whose
-- Z = Y x X points down with the fm3r/fm3l/fm5r nodes: "sinalTranslacao" maps vehicle axes onto it.

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1160

local min, max, cos, sin, pi = math.min, math.max, math.cos, math.sin, math.pi

local modeNames = {[0] = "desligado", [1] = "intermitente", [2] = "velocidade baixa", [3] = "velocidade alta"}
local mode = 0
local mist = false
local phase = 0      -- 0..1 through one wipe, 0 = parked
local wiping = false
local returned = false
local pauseTimer = 0

local angleMax = 68
local periodLow = 1.6
local periodHigh = 1.05
local pause = 3.5
local blades = {}
local soundNode = nil
local sound1, sound2 = nil, nil
local translationSign = {x = 1, y = 1, z = 1}
local debugAngle = nil -- fixed angle for checking the pantograph geometry (setDebugAngle)

local function message()
  guihooks.message("Limpador: " .. modeNames[mode], 3, "mi5_limpador")
end

local function setMode(m)
  mode = clamp(m, 0, 3)
  electrics.values.mi5_limpador_modo = mode
  pauseTimer = 0
  message()
end

local function cycle()
  setMode((mode + 1) % 4)
end

local function setMist(on)
  mist = on and true or false
end

local function play(file)
  if file and soundNode then
    sounds.playSoundOnceAtNode(file, soundNode, 0.7, 1)
  end
end

-- Rodrigues rotation of v about the unit axis k
local function rotate(v, k, a)
  local c, s = cos(a), sin(a)
  local kv = k.x * v.x + k.y * v.y + k.z * v.z
  local cx = k.y * v.z - k.z * v.y
  local cy = k.z * v.x - k.x * v.z
  local cz = k.x * v.y - k.y * v.x
  return v.x * c + cx * s + k.x * kv * (1 - c), v.y * c + cy * s + k.y * kv * (1 - c), v.z * c + cz * s + k.z * kv * (1 - c)
end

local function findProps()
  local props = v.data.props or {}
  for _, b in ipairs(blades) do
    b.prop = nil
    for i = 0, tableSizeC(props) - 1 do
      local p = props[i]
      if p and p.mesh == b.mesh then
        b.prop = p
        break
      end
    end
    if not b.prop then
      log("W", "mi5_limpadores", "Blade prop not found: " .. tostring(b.mesh))
    end
  end
end

local function updateBlades(angle)
  local a = angle * pi / 180
  for _, b in ipairs(blades) do
    local p = b.prop
    if p and p.pid then
      p.disabled = true -- props.lua would reset the translation every frame
      local x, y, z = rotate(b.arm, b.axis, a * b.sign)
      obj:propUpdate(p.pid, (x - b.arm.x) * translationSign.x, (y - b.arm.y) * translationSign.y, (z - b.arm.z) * translationSign.z,
        0, 0, 0, not p.hidden, 1, 1)
    end
  end
end

local function updateGFX(dt)
  local active = (mode > 0 or mist) and (electrics.values.ignitionLevel or 0) >= 1

  if not wiping then
    if active then
      if mode == 1 and not mist then
        pauseTimer = pauseTimer - dt
        if pauseTimer <= 0 then
          wiping = true
        end
      else
        wiping = true
      end
      if wiping then
        phase = 0
        returned = false
        play(sound1)
      end
    end
  end

  if wiping then
    local period = (mode == 3 and not mist) and periodHigh or periodLow
    phase = phase + dt / period
    if phase >= 0.5 and not returned then
      returned = true
      play(sound2)
    end
    if phase >= 1 then
      phase = 0
      wiping = false
      pauseTimer = pause
    end
  end

  local angle = debugAngle or angleMax * (1 - cos(2 * pi * phase)) * 0.5
  electrics.values.mi5_limpador_ang = angle
  updateBlades(angle)
end

local function reset()
  mode = 0
  mist = false
  phase = 0
  wiping = false
  pauseTimer = 0
  electrics.values.mi5_limpador_modo = 0
  electrics.values.mi5_limpador_ang = 0
end

local function init(jbeamData)
  angleMax = jbeamData.anguloMax or angleMax
  periodLow = jbeamData.periodoBaixa or periodLow
  periodHigh = jbeamData.periodoAlta or periodHigh
  pause = jbeamData.pausaIntermitente or pause
  local ts = jbeamData.sinalTranslacao
  if type(ts) == "table" then
    translationSign = {x = ts.x or ts[1] or 1, y = ts.y or ts[2] or 1, z = ts.z or ts[3] or 1}
  end
  blades = {}
  for _, w in pairs(jbeamData.limpadores or {}) do
    local arm, axis = w.braco, w.eixo
    table.insert(blades, {
      mesh = w.palheta,
      arm = {x = arm[1], y = arm[2], z = arm[3]},
      axis = {x = axis[1], y = axis[2], z = axis[3]},
      sign = w.sinal or 1
    })
  end
  reset()
end

local function initSecondStage(jbeamData)
  findProps()
end

local function initSounds(jbeamData)
  soundNode = beamstate.nodeNameMap[jbeamData.somNode or "fp4"]
  sound1 = jbeamData.som1
  sound2 = jbeamData.som2
end

M.init = init
M.initSecondStage = initSecondStage
M.initSounds = initSounds
M.reset = reset
M.updateGFX = updateGFX

M.cycle = cycle
M.setMode = setMode
M.setMist = setMist
M.setDebugAngle = function(a) debugAngle = a end

return M
