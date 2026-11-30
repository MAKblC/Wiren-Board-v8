# Интерфейс v2

`scp .\wb8-ui-v2\templates\index.html root@192.168.1.100:/mnt/data/hydroponics/templates/`

`scp .\wb8-ui-v2\static\style.css root@192.168.1.100:/mnt/data/hydroponics/static/`

`scp .\wb8-ui-v2\static\script.js root@192.168.1.100:/mnt/data/hydroponics/static/`



`scp -r .\wb8-ui-v2\templates .\wb8-ui-v2\static root@192.168.1.100:/mnt/data/hydroponics/`


`ssh root@192.168.1.100 "systemctl restart hydroponics"`

Заменить templates/index.html, static/style.css, static/script.js. Можно открыть HTML прямо в браузере и нажать «Запустить локальную демонстрацию». Демонстрация не подключена к оборудованию; таймеры работают только пока открыта страница, журнал в localStorage (до 2000 записей), CSV доступен, XLSX требует серверного экспортёра. Часовой пояс демонстрации Europe/Moscow, 3 яруса и имя разработчика — примеры. Дозаторы в проверке намеренно заблокированы до реализации ограниченных импульсов на сервере. Старый API v1 доступен только на чтение; новые команды не отправляются ему.

## Контракт для будущего Python-сервера
GET /api/status возвращает apiVersion: 2, connected: true, serverTime (ISO 8601 с зоной), timezone (IANA), mode (auto/manual/check), sensors (temperature, humidity, co2, water_level, ph, ec; null при отказе), actuators (pump, valve_supply, valve_drain, ph_up, ph_down, nutrient_a, nutrient_b, light1, light2, light3, fan, aerator; boolean/null), limits (ключ датчика: [min,max]), schedule (массив {id,device,start,end} с HH:MM), day (целое) или dayBase/dayDate (YYYY-MM-DD), process ({kind: idle/mix/drain/done, step, addedA, addedB,total,next — миллисекунды Unix}).
POST JSON /api/mode {mode}; /api/day {day}; /api/mix {phMin,phMax,a,b,portion}; /api/drain {}; /api/stop {}; /api/limits {limits}; /api/schedule {device,start,end}; /api/schedule/delete {id}; /api/relay {device,state}. GET /api/events -> {events:[{time,type,message}]} (ISO 8601). GET /api/events/export?format=csv|xlsx&type=&from=&to=&q= — файл с фильтрами.

Сервер обязан самостоятельно проверять команды, блокировки, свежесть датчиков, подтверждение клапанов, пределы дозирования, калибровку мл/сек, тайм-аут коррекции pH, взаимное исключение насосов реагентов и ожидание 30 секунд после окончания импульса. При отказе уровня или низком уровне насос отключается независимо от режима. Не принимать ручные команды, нарушающие блокировки. Реализовать аппаратные защиты, авторизацию, устойчивый планировщик, хранение уставок и журнала в SQLite, счётчик по локальной календарной дате и systemd. Не переносить демонстрационный алгоритм в промышленное управление. На сервере требуется определить реальные уставки EC, безопасный уровень, схему каналов, число ярусов, правила полива и дозирования. Интерфейс не реализует эти серверные функции и не гарантирует их выполнение. 
