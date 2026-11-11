-- Rear differential lock. The modes are the stock differential's (diffType open/locked), toggled by the stock Alt+D
-- action, the simple powertrain control or the dashboard button. This keeps the lock below the speed limit, clears the
-- lock spring wind-up at every change and publishes the state to the central display.
local M = {type = "auxilliary", defaultOrder = 1100}
local deviceName = "differential_R"
local messageCategory = "vehicle.powertrain.diffmode." .. deviceName
local device
local maxSpeedKmh = 30
local locked = false

local function setLocked(value, message)
  locked = value
  device.diffAngle = 0
  guihooks.message(message, 5, messageCategory)
end

local function updateGFX(dt)
  if not device then return end
  local wantsLock = device.mode == "locked"
  -- ground speed, not wheelspeed: a spinning wheel is exactly when the lock has to stay in
  if wantsLock and (electrics.values.airspeed or 0) * 3.6 > maxSpeedKmh then
    powertrain.setDeviceMode(deviceName, "open")
    setLocked(false, locked and ("Trava do diferencial solta: acima de " .. maxSpeedKmh .. " km/h")
      or ("Trava do diferencial: so abaixo de " .. maxSpeedKmh .. " km/h"))
  elseif wantsLock ~= locked then
    setLocked(wantsLock, wantsLock and "Diferencial traseiro: TRAVADO" or "Diferencial traseiro: aberto")
  end
  electrics.values.mi5_trava_dif = locked and 1 or 0
end

local function reset()
  locked = device ~= nil and device.mode == "locked"
end

local function init(jbeamData)
  maxSpeedKmh = jbeamData.velocidadeMaxKmh or maxSpeedKmh
  device = powertrain.getDevice(deviceName)
  if not device then
    log("E", "mi5_trava_diferencial", "Differential device not found: " .. deviceName)
  end
  reset()
end

M.init = init
M.reset = reset
M.updateGFX = updateGFX
return M
