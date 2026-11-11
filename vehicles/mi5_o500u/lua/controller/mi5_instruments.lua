-- Additional electrics for the converted Millenium V dashboard, and the central display (FIS) between the dials:
-- boot screen with the brand, clock, temperatures, gear, retarder, A/C, route and warnings.
local M = {type = "auxilliary", defaultOrder = 1100}
local htmlTexture = require('htmlTexture')
local timer = 0
local brand, model = "MERCEDES-BENZ", "O 500 U"
local dashTexture = '@mi5Dashboard'

local function hasPart(name)
  for _, p in pairs(v.data.activeParts or {}) do
    if p == name then return true end
  end
  return false
end

local function clock()
  local ok, s = pcall(os.date, "%H:%M")
  return ok and s or ""
end

local function init()
  timer = 0
  if hasPart("mi5_o500u_marca_volvo") then
    brand, model = "VOLVO", "B250RLE"
  elseif hasPart("mi5_o500ua_frame") then
    brand, model = "MERCEDES-BENZ", "O 500 UA"
  else
    brand, model = "MERCEDES-BENZ", "O 500 U"
  end
  if brand == "VOLVO" then
    -- central display of the Volvo cluster (wider than the Mercedes one)
    dashTexture = '@mi5DashVolvo'
    htmlTexture.create(dashTexture,'local://local/vehicles/mi5_o500u/display/dashboard_volvo.html',384,256,10,'automatic')
  else
    dashTexture = '@mi5Dashboard'
    htmlTexture.create(dashTexture,'local://local/vehicles/mi5_o500u/display/dashboard.html',256,384,10,'automatic')
  end
end

local function updateGFX(dt)
  local e = electrics.values
  e.running = (e.ignitionLevel or 0) > 0 and 1 or 0
  -- saloon lights come from mi5_cabine when that part is fitted
  if not controller.getController("mi5_cabine") then
    e.interior = e.lowbeam or 0
  end
  local tank = energyStorage.getStorage("mainAirTank")
  e.airpressure = tank and math.max(0, (tank.currentPressure or 101325) - 101325) / 1000 or 0
  timer = timer + dt
  if timer >= 0.1 then
    timer = 0
    htmlTexture.call(dashTexture,'update',{
      ign = e.ignitionLevel or 0, speed = (e.wheelspeed or 0) * 3.6, rpm = e.rpm or 0, gear = e.gear or 'N', gearIndex = e.gearIndex or 0,
      fuel = e.fuel or 0, air = e.airpressure, doors = e.dooropen or 0, ret = e.retarder or 0, kneel = e.kneel or 0,
      park = e.parkingbrake or 0, limit = e.mi5_limitador or 0,
      ac = e.mi5_ac or 0, acSet = e.mi5_ac_set or 0, acComp = e.mi5_ac_comp or 0, tCab = e.mi5_temp_cabine, tOut = e.mi5_temp_externa,
      linha = e.mi5_linha or '', odo = (e.odometer or 0) / 1000, trip = (e.trip or 0) / 1000, clock = clock(),
      brand = brand, model = model, wiper = e.mi5_limpador_modo or 0, difLock = e.mi5_trava_dif or 0
    })
  end
end
M.updateGFX = updateGFX
M.init = init
M.reset = function() timer = 0 end
return M
