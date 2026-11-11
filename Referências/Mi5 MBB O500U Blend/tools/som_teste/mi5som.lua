-- Scripted drive for the sound test. Logs time, rpm, engine load, gear, speed, throttle, turbo
-- rpm ratio and boost to mi5som/<name>.json (userpath/current).
--   "longo": idle 6 s, full throttle to 30 s, coast to 40 s, brake to 46 s, stop at 52 s
--   "curto": idle 5 s, full throttle to 18 s, coast to 23 s, stop at 25 s
local M = {}
local t, active, rows, name = 0, false, {}, "run"
local P = {}
local clock = os.clockhp or os.clock
local wall0 = 0
local PROFILES = {
  longo = {idle = 6, pull = 30, coast = 40, brake = 46, stop = 52},
  curto = {idle = 5, pull = 18, coast = 23, brake = 23, stop = 25},
}

local function inputs(tt)
  if tt < P.idle then return 0, 0, 1 end
  if tt < P.pull then return 1, 0, 0 end
  if tt < P.coast then return 0, 0, 0 end
  if tt < P.brake then return 0, 0.45, 0 end
  return 0, 0, 1
end

local function start(n, profile)
  t, active, rows, name = 0, true, {}, n or "run"
  P = PROFILES[profile or "longo"]
  wall0 = clock()
end

local function updateGFX(dt)
  if not active then return end
  t = t + dt
  local th, br, pb = inputs(t)
  input.event("throttle", th, FILTER_DIRECT)
  input.event("brake", br, FILTER_DIRECT)
  input.event("parkingbrake", pb, FILTER_DIRECT)
  local e = electrics.values
  local eng = powertrain.getDevice("mainEngine")
  rows[#rows + 1] = {t, e.rpm or 0, eng and eng.engineLoad or 0, e.gearIndex or 0, (e.wheelspeed or 0) * 3.6, th,
    (e.turboRpmRatio or 0) / 580, e.turboBoost or 0, clock() - wall0}
  if t > P.stop then
    active = false
    jsonWriteFile("mi5som/" .. name .. ".json", rows)
    writeFile("mi5som/" .. name .. ".done", "ok")
  end
end

M.start = start
M.updateGFX = updateGFX
return M
