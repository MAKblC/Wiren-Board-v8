# API v3
GET `/api/status` — единый снимок: apiVersion=3, serverTime, timezone, mode, sensors, actuators (подтверждённое состояние bool/null), pending (список ожидающих подтверждения каналов), simulation, controlEnabled, processControlEnabled, testChannels, displayConnected, limits, schedule, day/dayBase/dayDate, culture/week/cultures, cycle {day,night}, alarms, process, webUrl. В реальном режиме недоступные значения null. Обе панели работают с общим состоянием.

POST JSON:

| URL | Тело |
|---|---|
| /api/mode | {"mode":"manual"} (auto/manual/check) |
| /api/day | {"day":0} (0..100) |
| /api/culture | {"culture":0,"week":1} |
| /api/cycle | {"day":"07:00","night":"19:00"} |
| /api/limits | {"limits":{"temperature":[20,26],"humidity":[50,75],"co2":[400,1200],"water_level":[20,100],"ph":[5.5,6.5],"ec":[1.2,2.2]}} |
| /api/limit | {"sensor":"ph","min":5.5,"max":6.5} |
| /api/schedule | {"device":"light1","start":"07:00","end":"19:00"} |
| /api/schedule/delete | {"id":"..."} |
| /api/relay | {"device":"light1","state":true} |
| /api/mix | {"phMin":5.5,"phMax":6.5,"a":10,"b":10,"portion":2} |
| /api/drain | {} |
| /api/stop | {} |

Успех — {"ok":true}; физическая команда принята, но не гарантирует срабатывание: фактическое состояние и pending проверяются в следующем GET. Отказ HTTP 400 {"error":"..."}. Реальные mix/drain/stop запрещены; реле только в разрешённом стендовом режиме. Снимок не является подтверждением механического движения клапана или насоса.

GET `/api/events` — последние 500 событий (time,type,object,value,initiator,status,message). GET `/api/events/export?format=csv|xlsx&type=&from=&to=&q=` — экспорт фильтрованной истории. Инициаторы дисплей/web-сервер/система. Доступ без авторизации — только изолированная сеть/SSH. 
