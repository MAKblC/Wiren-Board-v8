# Wiren Board 8 — краткий практикум по Linux и терминалу

Учебный материал к репозиторию **Wiren-Board-v8**: базовый сервер → v2 → v2.5 → v2.6 → v3. Цель — понимать команды, а не просто копировать их. Git на контроллере не требуется.

> Во всех примерах IP `192.168.1.100` условный. Подставьте адрес своего WB8. Команды установки рассчитаны на SSH-пользователя root. Начинайте с симуляции; перед остановкой или обновлением работающей автоматики завершите процессы, подтвердите отключение нагрузок и при необходимости снимите питание. Остановка Python не гарантирует выключения физических реле.

## 1. Где вводить команды

**ПК (Windows, PowerShell)** — хранение исходников, копирование файлов, подключение по SSH.

**WB8 (Debian Linux)** — установка библиотек, запуск Python, настройка служб, работа с MQTT и RS-485.

На ПК откройте PowerShell в папке репозитория (например, через VS Code → Terminal → New Terminal).

```powershell
Get-Location
Get-ChildItem
cd 'C:\Projects\Wiren-Board-v8'
ssh root@192.168.1.100
```

`Get-Location` показывает текущую папку, `Get-ChildItem` — её содержимое. `cd` меняет папку. После `ssh` в том же окне вы уже вводите команды Linux на контроллере. При первом подключении проверьте отпечаток ключа; пароль при вводе не отображается. Для возврата в PowerShell выполните `exit`. Для смены заводского пароля на WB8 — `passwd`.

На контроллере:

```bash
hostname
whoami
pwd
ip -br addr
cat /etc/os-release
python3 --version
```

Это имя устройства, текущий пользователь, текущий каталог, сетевые адреса, версия ОС и Python соответственно. `Ctrl+C` прерывает программу в переднем плане, `Tab` дополняет имя файла, стрелка вверх возвращает предыдущую команду.

## 2. Где хранить файлы и почему

| Путь на WB8 | Назначение |
|---|---|
| `/tmp/` | Временная загрузка архива/исходников перед установкой. Не рассчитывайте на сохранение после перезагрузки. |
| `/mnt/data/` | Постоянный раздел данных контроллера, используемый в этом проекте. |
| `/mnt/data/hydroponics/` | Базовый Python-сервер и UI v1/v2. |
| `/mnt/data/hydroponics-v25/` | Самостоятельная серверная версия v2.5. |
| `/mnt/data/hydroponics-v25-state/` | SQLite и постоянное состояние v2.5. |
| `/mnt/data/wb8-nextion-basic-v2.6/` | Отдельный тест дисплея; не заменяет v2.5. |
| `/mnt/data/hydroponics-v3/` | Сервер с Nextion. |
| `/mnt/data/hydroponics-v3-state/` | Отдельная SQLite-база v3. |
| `/etc/systemd/system/` | Описание системных служб `.service`. |
| `/dev/` | Файлы устройств Linux, в частности последовательных портов. Не папка для исходников. |

Почему код отдельно от базы? Код можно заменять, не уничтожая журнал и настройки. Базы v2.5 и v3 автоматически не мигрируют. Проверить место и раздел: `df -h /mnt/data` и `findmnt -T /mnt/data`.

Типовая структура приложения:

```text
hydroponics-v25/
├── app.py             # Flask, HTTP API, запуск сервера
├── controller.py      # автономные алгоритмы (с v2.5)
├── mqtt_driver.py     # связь с оборудованием
├── config.json        # настройки сети, MQTT и оборудования
├── templates/
│   └── index.html      # HTML-шаблон страницы
├── static/
│   ├── style.css       # внешний вид
│   └── script.js       # обновление интерфейса и команды
├── deploy/            # установщик и описание службы
└── tests/             # автоматические тесты
```

Flask по умолчанию ищет HTML-шаблоны в `templates`, а CSS/JS отдаёт из `static` по URL `/static/...`. Это соглашение Flask, не требование Linux. `app.py` и модули лежат рядом, чтобы импорты и пути проекта были предсказуемыми. В v3 дополнительно есть `nextion_driver.py` и `nextion/` (инструкция и события для редактора HMI).

## 3. Основные команды Linux

| Команда | Что делает |
|---|---|
| `pwd` | Показывает текущую папку |
| `ls -la` | Список файлов, включая скрытые, с правами и владельцами |
| `cd /mnt/data` | Переходит по абсолютному пути |
| `cd ..` | Поднимается на один уровень |
| `mkdir -p /mnt/data/demo` | Создаёт каталог и недостающие родительские папки |
| `cp a.txt b.txt` | Копирует файл |
| `cp -a source backup` | Копирует дерево с сохранением атрибутов |
| `mv a.txt b.txt` | Перемещает или переименовывает |
| `cat config.json` | Показывает файл целиком |
| `less config.json` | Просмотр с прокруткой; выход `q` |
| `nano config.json` | Редактирует файл |
| `rm file.txt` | Удаляет файл без корзины |
| `df -h` | Свободное место на разделах |
| `du -sh /mnt/data/hydroponics-v25` | Размер каталога |

Абсолютный путь начинается с `/`, относительный — от текущей папки. `.` означает текущую папку. Имена в Linux чувствительны к регистру. В nano: `Ctrl+O`, Enter — сохранить; `Ctrl+X` — выйти. Не применяйте `rm -rf` или `chmod -R 777` для устранения ошибок.

## 4. Передача файлов с ПК через SCP

Команда выполняется **в PowerShell**, не внутри SSH:

```powershell
scp .\templates\index.html root@192.168.1.100:/mnt/data/hydroponics/templates/
scp -r .\wb8-ui-v2\templates .\wb8-ui-v2\static root@192.168.1.100:/mnt/data/hydroponics/
```

`scp` копирует по SSH; `-r` нужен для каталогов. До двоеточия — адрес удалённого компьютера, после — путь на нём. Здесь целевой каталог уже существует. Совпадающие имена файлов перезаписываются, лишние старые файлы не удаляются.

Обратное копирование (с WB8 на ПК):

```powershell
scp root@192.168.1.100:/mnt/data/hydroponics/config.json .\config-backup.json
```

Для пути с пробелами используйте кавычки. При ошибке `No such file or directory` проверьте текущий каталог ПК и существование целевого каталога на WB8.

## 5. Установка пакетов и ручной запуск

На WB8:

```bash
apt update
apt install -y python3 python3-flask python3-waitress python3-paho-mqtt mosquitto-clients
```

`apt update` обновляет индекс пакетов (не обновляет всю ОС); `apt install` устанавливает выбранные пакеты. `-y` подтверждает установку. Для v2.5/v3 нужен также `python3-openpyxl` (XLSX), для Nextion — `python3-serial` (pyserial). Штатный Mosquitto уже обычно установлен на WB8. Не выполняйте полное обновление ОС ради установки проекта.

Ручной запуск базового сервера (только если его служба остановлена и порт свободен):

```bash
cd /mnt/data/hydroponics
python3 app.py
```

`app.py` запускает HTTP-сервер Waitress с приложением Flask. Для остановки — `Ctrl+C`. Такой запуск привязан к сеансу терминала. Для постоянной работы используется systemd. Не запускайте одновременно ручную копию и службу: они могут конфликтовать за HTTP-порт и оборудование.

## 6. Адрес сервера, порт и SSH-туннель

По умолчанию проекты слушают `127.0.0.1:8080` — только внутри контроллера. Штатный интерфейс WB находится на собственном HTTP-порту и не заменяется.

На WB8:

```bash
ss -ltnp | grep ':8080'
curl -i http://127.0.0.1:8080/api/status
```

`ss` показывает слушающие TCP-порты и процессы; `grep` фильтрует строки; `curl` проверяет HTTP-ответ (если утилита отсутствует, установите пакет curl). Пустой вывод `ss | grep` обычно означает, что соответствующего слушателя нет.

В **отдельном PowerShell** на ПК:

```powershell
ssh -N -L 8080:127.0.0.1:8080 root@192.168.1.100
```

Откройте `http://localhost:8080`. `-N` не запускает удалённую оболочку, `-L` перенаправляет локальный порт 8080 ПК на порт 8080 WB8. Окно должно оставаться открытым. Если порт ПК занят, используйте `-L 8081:127.0.0.1:8080` и `http://localhost:8081`.

Для доступа из локальной сети без туннеля можно изменить существующее поле `host` в `config.json` на `0.0.0.0` и перезапустить службу. Тогда адрес — `http://192.168.1.100:8080`. В v3 также настройте `web_url` для QR. Без авторизации это допустимо только в изолированной учебной сети, не открывайте порт в интернет.

## 7. systemd — запуск сервера как службы

| Версия | Имя службы |
|---|---|
| База и v2 | `hydroponics` |
| v2.5 | `hydroponics-v25` |
| v2.6 | Нет службы; отдельный `demo.py` |
| v3 | `hydroponics-v3` |

Примеры на v2.5, для других версий заменяйте имя:

```bash
systemctl status hydroponics-v25
systemctl start hydroponics-v25
systemctl stop hydroponics-v25
systemctl restart hydroponics-v25
systemctl enable hydroponics-v25
systemctl disable hydroponics-v25
systemctl disable --now hydroponics-v25
systemctl is-active hydroponics-v25
systemctl cat hydroponics-v25
```

`start/stop` запускают/останавливают сейчас; `enable/disable` включают/выключают автозапуск, сами по себе не меняют текущего состояния. `--now` выполняет и действие сейчас. `restart` перечитывает код и конфигурацию при новом запуске. `cat` показывает фактическое описание службы. `q` — выход из длинного вывода статуса.

Упрощённое описание службы:

```ini
[Unit]
Description=Hydroponics v2.5
After=network.target mosquitto.service
[Service]
User=hydroponics
WorkingDirectory=/mnt/data/hydroponics-v25
Environment=HYDRO_DB=/mnt/data/hydroponics-v25-state/state.sqlite3
ExecStart=/usr/bin/python3 /mnt/data/hydroponics-v25/app.py
Restart=on-failure
[Install]
WantedBy=multi-user.target
```

`User` — пользователь процесса (не root); `WorkingDirectory` — рабочая папка; `ExecStart` — исполняемая команда; `Environment` — путь базы; `After` — порядок запуска, но не гарантия готовности MQTT; `Restart` — политика восстановления. Реальные файлы служб уже есть в `deploy/`.

После изменения самого `.service`:

```bash
systemctl daemon-reload
systemctl restart hydroponics-v25
```

`daemon-reload` нужен для изменения описания службы, а не для обычной правки Python/HTML.

## 8. Переход между версиями проекта

### База: первая установка

В PowerShell из папки, содержащей распакованный базовый проект (`wb8-hydroponics`; если исходники лежат в корне репозитория, используйте фактическое имя папки):

```powershell
scp -r .\wb8-hydroponics root@192.168.1.100:/tmp/
ssh root@192.168.1.100
```

На WB8:

```bash
cd /tmp/wb8-hydroponics
bash deploy/install.sh
systemctl status hydroponics
```

Установщик базовой версии создаёт `/mnt/data/hydroponics`, устанавливает зависимости и службу, включает автозапуск и сразу запускает её. Если проект уже установлен, установщик защищает существующий config.json от перезаписи; обновляйте вручную после резервирования.

### База → v2: замена только веб-интерфейса

Сначала на WB8 сохраните копию исходного UI (например, в составе резервной копии проекта):

```bash
cp -a /mnt/data/hydroponics /mnt/data/hydroponics-backup-$(date +%Y%m%d-%H%M%S)
exit
```

На ПК:

```powershell
scp -r .\wb8-ui-v2\templates .\wb8-ui-v2\static root@192.168.1.100:/mnt/data/hydroponics/
ssh root@192.168.1.100
```

На WB8, при необходимости перечитать HTML после безопасной остановки процессов:

```bash
systemctl restart hydroponics
```

В браузере — `Ctrl+F5`. В v2 новые API отсутствуют в базовом Python-сервере, расширенные функции проверяйте в локальной демонстрации. Для CSS/JS перезапуск обычно не нужен; Flask может кэшировать шаблоны HTML.

### v2 → v2.5: отдельный автономный сервер

На ПК:

```powershell
scp -r .\wb8-automation-v2.5 root@192.168.1.100:/tmp/
ssh root@192.168.1.100
```

На WB8 (после безопасной остановки оборудования):

```bash
systemctl disable --now hydroponics
cd /tmp/wb8-automation-v2.5
bash deploy/install.sh
ss -ltnp | grep ':8080'
systemctl start hydroponics-v25
systemctl status hydroponics-v25
```

Установщик v2.5 включает автозапуск, но **не запускает сервер сразу**. Проверка порта может не вывести ничего — это ожидаемо при свободном порте; если порт занят, определите процесс до запуска. Старая папка остаётся. Симуляция и автоматика теперь на Python, браузер только отображает состояние и передаёт команды. Реальные замес/слив заблокированы; физические расписания требуют настройки и подтверждённых защит.

### v2.5 + v2.6: отдельный тест Nextion

На ПК сначала создайте HMI по `NEXTION.md` в Nextion Editor и загрузите скомпилированный TFT на дисплей. Затем:

```powershell
scp -r .\wb8-nextion-basic-v2.6 root@192.168.1.100:/mnt/data/
ssh root@192.168.1.100
```

На WB8:

```bash
apt update
apt install -y python3-serial
ls -l /dev/ttyRS485*
fuser -v /dev/ttyRS485-2
cd /mnt/data/wb8-nextion-basic-v2.6
python3 demo.py --port /dev/ttyRS485-2
```

Имя порта условное. Выделите свободный RS-485 для Nextion и исключите только этот порт из конфигурации `wb-mqtt-serial`; остальные оставьте для Modbus. Тест использует 9600 бод, 8N1. Проверяет время, виртуальную температуру, кнопку и потерю связи. v2.5 может продолжать работать, если нет конфликта за оборудование/порт. Остановите demo через `Ctrl+C` перед переходом к v3.

### v2.5 → v3: единый сервер с дисплеем

На ПК:

```powershell
scp -r .\wb8-nextion-v3 root@192.168.1.100:/tmp/
ssh root@192.168.1.100
```

На WB8 после безопасного завершения процессов:

```bash
systemctl disable --now hydroponics-v25
cd /tmp/wb8-nextion-v3
bash deploy/install.sh
ss -ltnp | grep ':8080'
systemctl start hydroponics-v3
systemctl status hydroponics-v3
```

v3 тоже требует отдельной команды start. База и код v2.5 сохраняются отдельно. Nextion по умолчанию выключен; после создания HMI v3 по `nextion/EDITOR.md` настройте `nextion.enabled`, `nextion.port`, `nextion.baud` в config.json и перезапустите службу. **В v3 скорость 38400**, в v2.6 — 9600; это разные HMI и протоколы. Python-файлы не заменяют прошивку дисплея. Физическая автоматика v3 не эквивалентна v2.5: в данном архиве v3 реальные расписания, замес и слив не активированы.

## 9. Обновление установленного проекта и откат

Установщики v2.5/v3 предназначены для первой установки и откажутся перезаписывать существующий config.json. Для обычной правки копируйте только изменённые файлы. Например, на ПК:

```powershell
scp .\wb8-automation-v2.5\controller.py root@192.168.1.100:/mnt/data/hydroponics-v25/
```

Перед изменением Python остановите службу после безопасного завершения процесса; после копирования проверьте синтаксис и запустите её. Для согласованных изменений API копируйте одновременно соответствующий сервер и UI. Не заменяйте настроенный `config.json` заводским без проверки.

Резервирование v2.5 (на WB8, служба уже безопасно остановлена):

```bash
BACKUP=/mnt/data/backup-v25-$(date +%Y%m%d-%H%M%S)
mkdir -p "$BACKUP"
cp -a /mnt/data/hydroponics-v25 /mnt/data/hydroponics-v25-state "$BACKUP/"
ls -la "$BACKUP"
```

Копирование SQLite при остановленной службе позволяет сохранить согласованный набор файлов. Отдельно храните резервную копию на ПК. При откате с v3 на ранее установленную v2.5 сначала безопасно остановите оборудование и тест дисплея, затем:

```bash
systemctl disable --now hydroponics-v3
systemctl enable --now hydroponics-v25
systemctl status hydroponics-v25
```

Проверьте конфигурацию, режим симуляции, отсутствие конфликтов за порт и состояние оборудования до возобновления управления. Если старый HMI несовместим, загрузите соответствующую версию отдельно.

## 10. Настройки, права и диагностика

На WB8:

```bash
cd /mnt/data/hydroponics-v25
nano config.json
python3 -m json.tool config.json
ls -l config.json
id hydroponics
ls -ld /mnt/data/hydroponics-v25-state
```

JSON не допускает комментариев и лишних запятых. `json.tool` проверяет синтаксис, но не правильность уставок. Код принадлежит root, служба читает его от пользователя hydroponics, а каталог состояния должен быть доступен этому пользователю на запись. В v3 установщик добавляет hydroponics в группу dialout для последовательного порта; проверьте фактические права устройства. Не выдавайте всем права на запись.

```bash
journalctl -u hydroponics-v25 -n 50 --no-pager
journalctl -u hydroponics-v25 -f
journalctl -u hydroponics-v25 -b
```

Последние 50 строк, поток логов (выход `Ctrl+C`, сервер не останавливается), журнал текущей загрузки. Логи systemd — диагностика программы; технологический журнал v2.5/v3 — отдельная SQLite-база.

## 11. MQTT — проверка датчиков и реле

На WB8:

```bash
systemctl status mosquitto
systemctl status wb-mqtt-serial
mosquitto_sub -h localhost -t '/devices/#' -v
```

Mosquitto — брокер MQTT. `wb-mqtt-serial` опрашивает Modbus-устройства. `mosquitto_sub` подписывается на топики, `#` означает все вложенные уровни, `-v` показывает имя топика. Остановить просмотр — `Ctrl+C`.

Пример чтения (идентификатор условный):

```bash
mosquitto_sub -h localhost -t '/devices/wb-mr6c_10/controls/K1' -C 1 -W 3
```

`-C 1` завершает после одного сообщения, `-W 3` ограничивает ожидание. Для записи применяется суффикс `/on`. **Команды ниже обходят защиту Python: только на изолированном стенде с отключённой силовой нагрузкой, при остановленной автоматике и проверенном канале.**

```bash
mosquitto_pub -h localhost -t '/devices/wb-mr6c_10/controls/K1/on' -m '1'
mosquitto_pub -h localhost -t '/devices/wb-mr6c_10/controls/K1/on' -m '0'
```

`-m` задаёт сообщение: 1/0. В config.json указывают топик чтения без `/on`. Подтверждение реле не доказывает физическую работу насоса. Не используйте прямые MQTT-команды как штатный способ обхода аварийной защиты.

## 12. Минимум кода, который полезно понимать

Фрагменты ниже учебные, не заменяют готовые файлы проекта.

```python
from flask import Flask, render_template, jsonify, request
app = Flask(__name__)

@app.get('/')
def index():
    return render_template('index.html')

@app.get('/api/status')
def status():
    return jsonify({'temperature': 24.5})

if __name__ == '__main__':
    from waitress import serve
    serve(app, host='127.0.0.1', port=8080)
```

Маршрут `/` отдаёт HTML, `/api/status` — JSON. `request.get_json()` читает JSON тела запроса POST. `if __name__ ...` запускает сервер только при прямом выполнении файла, а не при импорте в тестах. Для старых версий Flask вместо `@app.get` используйте `@app.route(..., methods=['GET'])`.

```html
<link rel="stylesheet" href="/static/style.css">
<span id="temperature">--</span>
<script src="/static/script.js" defer></script>
```

```javascript
async function update() {
    const response = await fetch('/api/status');
    if (!response.ok) throw new Error('HTTP error');
    const data = await response.json();
    document.getElementById('temperature').textContent = data.temperature;
}
```

HTML задаёт элементы, CSS — оформление, JS — запросы к API. `fetch` получает HTTP-ответ, `await` ждёт его, `textContent` обновляет элемент. В реальном API проекта структура JSON отличается (см. API.md соответствующей версии). В v2.5/v3 таймер браузера не управляет технологией: цикл Python работает независимо.

MQTT: `client.subscribe(topic)` подписывает, `client.publish(topic, payload)` публикует; отправка ещё не подтверждает исполнение. SQLite: `sqlite3.connect(path)` открывает базу, `execute(...)` выполняет SQL, `commit()` сохраняет транзакцию. Nextion: `serial.Serial(port, baudrate=...)` открывает порт, `read(...)` и `write(...)` принимают/передают байты. Команды контроллер → Nextion завершаются тремя байтами `FF FF FF`, а форматы запросов v2.6/v3 различны.

## 13. Проверка перед запуском

```bash
cd /mnt/data/hydroponics-v25
python3 -m py_compile app.py controller.py mqtt_driver.py
python3 -m unittest discover -s tests -v
bash -n deploy/install.sh
```

`py_compile` проверяет синтаксис Python, `unittest` выполняет тесты, `bash -n` проверяет Bash без установки. Запускайте тесты на учебной копии/в симуляции, не на действующем оборудовании. В v2.6 из его каталога: `python3 -m unittest -v test_demo`. На ПК можно проверить JS командой `node --check .\wb8-ui-v2\static\script.js`, если Node.js установлен; для работы самой панели Node.js не нужен.

## 14. Типичные ошибки — что проверить первым

| Симптом | Диагностика |
|---|---|
| SSH не подключается | IP, кабель, сеть, пароль, `Test-NetConnection 192.168.1.100 -Port 22` на ПК |
| SCP не находит папку | `Get-Location` на ПК, `pwd` и `ls` на WB8 |
| ModuleNotFoundError | Установить соответствующий пакет Python через apt |
| Address already in use | `ss -ltnp`, найти старую службу или ручной процесс |
| Служба failed | `systemctl status`, `journalctl -u ИМЯ -n 50` |
| Сайт не открывается | Проверить bind, порт, SSH-туннель, curl на WB8 |
| CSS/JS не загружаются | Пути `/static/...`, F12 → Network, Ctrl+F5 |
| API 404 | Несовместимы версии UI и Python; сверить API.md |
| Нет показаний MQTT | Проверить брокер, драйвер, топики и актуальность данных |
| SQLite permission denied | Права каталога состояния и пользователь службы |
| Nextion OFFLINE | 5 В, A/B, TX/RX, скорость, HMI, свободный порт (`fuser`) |

## 15. Короткий алгоритм обслуживания

1. Определить версию проекта, её каталог и имя службы.
2. Сохранить настройки и журнал; безопасно завершить активные процессы.
3. Остановить нужную службу (при обновлении только CSS/JS обычно не требуется).
4. Скопировать изменённые файлы с ПК через SCP.
5. Проверить синтаксис, зависимости, конфигурацию и доступность порта.
6. Запустить службу, проверить статус и логи, обновить страницу.
7. Проверить в симуляции; реальное управление разрешать только после стендовых испытаний.

---

Основа материала — ранее подготовленные архивы базового проекта, v2, v2.5, v2.6 и v3. Пути, имена служб и поведение установщиков сверены с их содержимым. Актуальная ветка GitHub и фактический контроллер не проверялись. Документация каждой версии (`README.md`, `API.md`, `TROUBLESHOOTING.md`, `NEXTION.md`/`nextion/EDITOR.md`) остаётся основным источником деталей.
