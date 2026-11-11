local M = {}
local t, stage, lastSample = 0, 0, 0
local samples = {}
local function report(label)
  local veh = getPlayerVehicle(0)
  if not veh then return end
  local vel = veh:getVelocity()
  local pos = veh:getPosition()
  local up = veh:getDirectionVectorUp()
  local row = {stage=label,time=t,speed=vel:length(),position={pos.x,pos.y,pos.z},up={up.x,up.y,up.z}}
  table.insert(samples,row)
  jsonWriteFile('mi5_qa_report.json', samples, true)
  log('I','MI5_QA',jsonEncode(row))
  veh:queueLuaCommand([[log('I','MI5_QA_VEH', dumps({rpm=electrics.values.rpm,gear=electrics.values.gear,brake=electrics.values.brake,throttle=electrics.values.throttle,door=electrics.values.doorLever,wheels=wheels.wheelCount,engine=powertrain.getDevice('mainEngine') and powertrain.getDevice('mainEngine').outputTorque1}))]])
end
local function onUpdate(dtReal,dtSim)
  t=t+dtReal
  if stage==0 and t>4 then
    stage=1; t=0
    log('I','MI5_QA','Starting smallgrid')
    freeroam_freeroam.startFreeroamByName('smallgrid',nil,false,false)
  elseif stage==1 and t>15 and getMissionFilename()~='' then
    stage=2; t=0
    log('I','MI5_QA','Spawning Millenium V')
    core_vehicles.spawnNewVehicle('mi5_o500u',{config='vehicles/mi5_o500u/urbano.pc',pos=vec3(0,0,0.8),rot=quat(0,0,0,1),autoEnterVehicle=true})
  elseif stage==2 and t>20 and getPlayerVehicle(0) then
    report('settled'); stage=3; t=0
    screenshot.doScreenshot(nil,nil,'mi5_qa_spawn','png')
    getPlayerVehicle(0):queueLuaCommand([[controller.mainController.setGearboxMode('arcade'); input.event('parkingbrake',0,1); input.event('throttle',1,1)]])
  elseif stage==3 then
    if t-lastSample>2 then report('accelerating'); lastSample=t end
    if t>22 then
      report('accelerated'); stage=4; t=0; lastSample=0
      getPlayerVehicle(0):queueLuaCommand([[input.event('throttle',0,1); input.event('brake',1,1)]])
    end
  elseif stage==4 and t>9 then
    report('braked'); stage=5; t=0
    getPlayerVehicle(0):queueLuaCommand([[input.event('brake',0,1); input.event('parkingbrake',1,1); controller.getControllerSafe('bus').toggleDoors()]])
  elseif stage==5 and t>5 then
    report('doors_open'); screenshot.doScreenshot(nil,nil,'mi5_qa_doors','png'); stage=6; t=0
    getPlayerVehicle(0):queueLuaCommand([[controller.getControllerSafe('bus').toggleDoors()]])
  elseif stage==6 and t>5 then
    report('complete'); stage=7
    log('I','MI5_QA','TEST COMPLETE')
    shutdown(0)
  end
end
M.onUpdate=onUpdate
M.onExtensionLoaded=function() log('I','MI5_QA','QA extension loaded') end
return M
