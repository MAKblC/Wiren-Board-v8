# Wiren Board 8: штатный веб-интерфейс и правила автоматизации

Краткий практикум для проекта «Сити-ферма». Все упражнения выполняются через браузер в локальной сети. Flask, Python, SSH и Интернет не требуются, если штатные сервисы контроллера уже работают.

## 1. Как устроена система

```text
Браузер → штатный WebUI → MQTT → wb-rules → MQTT → драйверы → оборудование
                              ↕
                        виртуальные устройства
```

WebUI отображает данные и передаёт команды. `wb-rules` выполняет JavaScript на самом контроллере, даже когда браузер закрыт. MQTT связывает компоненты. Правила хранятся в `/etc/wb-rules/`; при работе через браузер самостоятельно копировать туда файлы не нужно. Используем синтаксис ECMAScript 5 (`var`, обычные функции, без `async/await`, DOM и `fetch`).

## 2. Знакомство с интерфейсом

1. Подключить ноутбук и WB8 к одной локальной сети. Открыть `http://IP_КОНТРОЛЛЕРА`.
2. **Devices / Устройства** — данные датчиков, каналы реле, виртуальные устройства. Нажатие на название контрола позволяет узнать его путь `device/control`.
3. **Rules / Правила** — создание и редактирование JS-файлов. Нужны соответствующие права доступа.
4. **Widgets / Виджеты** и **Dashboards / Панели** — оформление пользовательской панели.
5. **History / История** — просмотр записанных показаний, если настроен сбор данных.
6. **Settings / Настройки** — конфигурирование драйверов, времени, сети.

Названия кнопок и расположение разделов зависят от релиза WebUI. Не изменяйте существующие системные правила ради упражнения.

## 3. Первое правило: число и кнопка

В Rules создайте `basic.js`, вставьте код и сохраните. Если редактор предлагает включить файл, включите его.

```javascript
defineVirtualDevice("basic_panel", {
    title: "Тестовая панель",
    cells: {
        counter: {title: "Число", type: "value", value: 0, readonly: true, order: 1},
        increment: {title: "Прибавить 1", type: "pushbutton", order: 2}
    }
});

defineRule("basic_increment", {
    whenChanged: "basic_panel/increment",
    then: function () {
        dev["basic_panel/counter"] += 1;
        log.info("Счетчик: {}", dev["basic_panel/counter"]);
    }
});
```

Откройте Devices → Тестовая панель. Нажмите кнопку несколько раз. Откройте ту же страницу на втором устройстве: значение общее. Сохранение числа после перезапуска не является целью упражнения.

### Как сделать виджет

В Widgets создайте виджет «Счетчик», добавьте два контрола `basic_panel/counter` и `basic_panel/increment`. В Dashboards создайте текстовую панель, включите редактирование, добавьте этот виджет и сохраните. В некоторых версиях виджет создаётся сразу из панели.

## 4. Основные конструкции wb-rules

| Конструкция | Назначение |
|---|---|
| `defineVirtualDevice(id, {...})` | Создать виртуальное устройство |
| `cells` | Описать его контролы |
| `type: "value"` | Числовой индикатор или ввод с `readonly: false` |
| `type: "switch"` | Переключатель |
| `type: "pushbutton"` | Кнопка без фиксации |
| `type: "text"` | Текст |
| `type: "range"` | Ползунок с границами |
| `dev["device/control"]` | Прочитать или записать значение |
| `defineRule(id, {...})` | Создать правило |
| `whenChanged` | Реакция на изменение / нажатие кнопки |
| `when: cron("0 0 0 * * *")` | Выполнение в полночь, шесть полей с секундами |
| `setInterval(fn, 1000)` | Повторять функцию раз в секунду |
| `setTimeout(fn, 30000)` | Вызвать функцию через 30 секунд |
| `log.info(...)` | Диагностическое сообщение |

Не присваивайте `dev[...]` на верхнем уровне файла: делайте это внутри обработчиков правил и таймеров.

## 5. Учебная сити-ферма: виртуальные датчики и исполнительные устройства

Создайте **отдельный** файл `farm_demo.js`. Следующие блоки разделов 5–9 добавляйте в него последовательно, сверху вниз. Каждый блок расширяет предыдущий. Не дублируйте идентификаторы. Все выходы здесь виртуальные: подключения настоящих насосов нет.

```javascript
defineVirtualDevice("farm_demo", {
    title: "Сити-ферма — симуляция",
    cells: {
        temp: {title: "Температура, C", type: "value", value: 24, readonly: false},
        humidity: {title: "Влажность, %", type: "value", value: 65, readonly: false},
        co2: {title: "CO2, ppm", type: "value", value: 650, readonly: false},
        level: {title: "Уровень, %", type: "value", value: 75, readonly: false},
        level_ok: {title: "Датчик уровня исправен", type: "switch", value: false},
        ph: {title: "pH", type: "value", value: 6.8, readonly: false},
        ec: {title: "EC, мСм/см", type: "value", value: 1.8, readonly: false},
        t_min: {title: "Температура мин.", type: "value", value: 20, readonly: false},
        t_max: {title: "Температура макс.", type: "value", value: 26, readonly: false},
        ph_min: {title: "pH мин.", type: "value", value: 5.5, readonly: false},
        ph_max: {title: "pH макс.", type: "value", value: 6.5, readonly: false},
        dose_ml: {title: "Мл каждого компонента", type: "value", value: 10, readonly: false},
        auto: {title: "Автоматический режим", type: "switch", value: false},
        pump_request: {title: "Проверка насоса", type: "switch", value: false},
        pump: {title: "Насос (состояние)", type: "switch", value: false, readonly: true},
        light1: {title: "Свет ярус 1", type: "switch", value: false, readonly: true},
        light2: {title: "Свет ярус 2", type: "switch", value: false, readonly: true},
        light3: {title: "Свет ярус 3", type: "switch", value: false, readonly: true},
        feed: {title: "Клапан подачи", type: "switch", value: false, readonly: true},
        drain: {title: "Клапан слива", type: "switch", value: false, readonly: true},
        mix_btn: {title: "Замешать раствор (демо)", type: "pushbutton"},
        drain_btn: {title: "Слить раствор (демо)", type: "pushbutton"},
        stop: {title: "Стоп", type: "pushbutton"},
        alarm: {title: "Отклонения", type: "text", value: "", readonly: true},
        stage: {title: "Состояние процесса", type: "text", value: "Остановлено", readonly: true},
        clock: {title: "Дата и время", type: "text", value: "", readonly: true}
    }
});
var F = "farm_demo/";
function get(k) { return dev[F + k]; }
function put(k, v) { dev[F + k] = v; }
function waterSafe() {
    var v = get("level");
    return get("level_ok") === true && typeof v === "number" && isFinite(v) && v >= 20 && v <= 100;
}
```

В Devices найдите новую панель. Изменяемые значения датчиков имитируют физические измерения. Установите `level_ok` в true для тестирования.

## 6. Контроль отклонений и единая защита насоса

Добавьте в тот же файл:

```javascript
var process = "idle";
var deadline = 0;
var dose = 0;
var mixMin = 0, mixMax = 0;
var phTimeout = 0;
var stopped = false;
function setPump(on) { put("pump", !!on && waterSafe() && !stopped); }
function stopProcess(reason) {
    process = "idle";
    deadline = 0;
    put("pump_request", false);
    setPump(false);
    put("feed", false);
    put("drain", false);
    put("stage", reason);
    log.info("Процесс: {}", reason);
}
defineRule("farm_demo_stop", {
    whenChanged: F + "stop",
    then: function () { stopped = true; stopProcess("Стоп"); }
});
defineRule("farm_demo_manual", {
    whenChanged: F + "pump_request",
    then: function (v) {
        if (v === true && process === "idle" && !get("auto") && waterSafe()) {
            stopped = false;
            setPump(true);
        } else if (process === "idle") { setPump(false); }
    }
});
function outside(v, lo, hi) {
    return typeof v !== "number" || !isFinite(v) || !isFinite(lo) || !isFinite(hi) || lo >= hi || v < lo || v > hi;
}
setInterval(function () {
    var a = [];
    if (!waterSafe()) {
        a.push("Уровень/датчик уровня");
        stopped = true;
        if (process !== "idle" || get("pump") || get("pump_request")) stopProcess("Защита насоса");
        setPump(false);
    }
    if (outside(get("temp"), get("t_min"), get("t_max"))) a.push("Температура");
    if (outside(get("humidity"), 50, 75)) a.push("Влажность");
    if (outside(get("co2"), 400, 1200)) a.push("CO2");
    if (outside(get("ph"), get("ph_min"), get("ph_max"))) a.push("pH");
    if (outside(get("ec"), 1.2, 2.2)) a.push("EC");
    var msg = a.length ? a.join(", ") : "Норма";
    if (get("alarm") !== msg) { put("alarm", msg); log.info("Состояние среды: {}", msg); }
    put("clock", new Date().toLocaleString());
}, 1000);
```

Проверка: включите ручной насос, снизьте уровень до 10 — насос выключится. Верните уровень: самопроизвольного пуска быть не должно. Для нового ручного запуска снова включите запрос. Для реального оборудования нужно проверять также MQTT-ошибки, таймаут получения достоверных измерений и состояние аппаратной защиты. Флаг `level_ok` здесь только учебный переключатель.

## 7. Расписание полива и досветки

Добавьте следующий блок. Для краткости интервалы заданы в коде; впоследствии их следует вынести в отдельные контролы с проверкой HH:MM и возможностью нескольких событий. Время берётся из часов контроллера.

```javascript
function inside(now, start, end) {
    if (start === end) return false;
    return start < end ? now >= start && now < end : now >= start || now < end;
}
defineRule("farm_demo_mode", {
    whenChanged: F + "auto",
    then: function () {
        stopProcess("Смена режима");
        stopped = true;
        put("light1", false); put("light2", false); put("light3", false);
        if (get("auto") && waterSafe()) stopped = false;
        log.info("Авто: {}", get("auto"));
    }
});
setInterval(function () {
    if (!get("auto") || stopped || process !== "idle" || !waterSafe()) return;
    var d = new Date();
    var m = d.getHours() * 60 + d.getMinutes();
    put("light1", inside(m, 7*60, 19*60));
    put("light2", inside(m, 8*60, 20*60));
    put("light3", inside(m, 9*60, 21*60));
    var irrigation = inside(m, 8*60, 8*60+15) || inside(m, 12*60, 12*60+15);
    put("feed", irrigation);
    put("drain", false);
    setPump(irrigation);
}, 1000);
```

Это учебный планировщик, а не утверждённая гидравлическая последовательность. Перед сохранением правил остановите реальные процессы. В настоящей системе нужны подтверждения положения клапанов и задержки перед пуском насоса. Для остановки света при аварии или Stop определите отдельную политику безопасности; этот пример Stop прежде всего прекращает операции с раствором.

## 8. Замес и слив: конечный автомат в JavaScript

Не используйте блокирующие циклы ожидания. Храните этап процесса и время перехода. Далее виртуальная коррекция pH выполняется изменением числа, а A и B обозначаются сообщениями, без включения дозаторов.

```javascript
defineRule("farm_demo_mix", {
    whenChanged: F + "mix_btn",
    then: function () {
        if (process !== "idle" || !get("auto") || !waterSafe()) return;
        var lo = get("ph_min"), hi = get("ph_max"), ml = get("dose_ml");
        if (!isFinite(lo) || !isFinite(hi) || lo < 0 || hi > 14 || lo >= hi ||
            !isFinite(ml) || ml <= 0 || ml > 100) { put("stage", "Некорректные уставки"); return; }
        stopped = false;
        dose = ml; mixMin = lo; mixMax = hi;
        put("feed", false); put("drain", false); setPump(true);
        process = "ph"; deadline = Date.now(); phTimeout = deadline + 120000;
        put("stage", "Коррекция pH (демо)");
    }
});
defineRule("farm_demo_drain", {
    whenChanged: F + "drain_btn",
    then: function () {
        if (process !== "idle" || !waterSafe()) return;
        stopped = false;
        put("feed", false); put("drain", true); setPump(true);
        process = "drain"; deadline = Date.now() + 1000;
        put("stage", "Слив (демо)");
    }
});
setInterval(function () {
    if (process === "idle") return;
    if (!waterSafe() || stopped) { stopProcess("Аварийная остановка"); return; }
    var now = Date.now();
    if (now < deadline) return;
    if (process === "ph") {
        var p = get("ph");
        if (!isFinite(p) || p < 0 || p > 14 || now >= phTimeout) { stopped = true; stopProcess("Ошибка pH"); return; }
        if (p < mixMin || p > mixMax) {
            put("ph", (p + (mixMin + mixMax)/2)/2);
            deadline = now + 1000;
        } else {
            put("stage", "A: " + dose + " мл (демо)");
            log.info("Доза A: {} мл (демо)", dose);
            process = "b"; deadline = now + 30000;
        }
    } else if (process === "b") {
        put("stage", "B: " + dose + " мл (демо)");
        log.info("Доза B: {} мл (демо)", dose);
        process = "finish"; deadline = now + 30000;
    } else if (process === "finish") {
        stopped = true; stopProcess("Замес завершен");
    } else if (process === "drain") {
        put("level", Math.max(0, get("level") - 5));
        deadline = now + 1000;
        if (!waterSafe()) { stopped = true; stopProcess("Слив завершен по порогу уровня"); }
    }
}, 200);
```

Алгоритм демонстрирует равные дозы A и B с паузой 30 секунд. Для физического дозирования понадобятся калибровка мл/с, ограничение импульсов и суммарной дозы, время перемешивания, проверка свежести pH, запрет одновременного включения реагентов, подтверждение клапанов и независимая защита от сухого хода. Не заменяйте виртуальные выходы настоящими реле в этом примере.

## 9. Счётчик дней и журнал

Счётчик удобно сделать отдельным правилом `farm_days.js`. Для сохранения используйте PersistentStorage; хранить дату начала и вычислять разность календарных дат лучше, чем просто прибавлять единицу в полночь: выключение контроллера не приведёт к пропуску дня.

```javascript
var psDays = new PersistentStorage("farm-days-demo", {global: true});
function dayNumber() {
    var d = new Date();
    return Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000);
}
defineVirtualDevice("farm_days", {
    title: "Дни выращивания",
    cells: {
        days: {type: "value", value: 0, readonly: true},
        input: {type: "value", value: 0, readonly: false},
        apply: {type: "pushbutton", title: "Установить"},
        reset: {type: "pushbutton", title: "Сброс"}
    }
});
function updateDays() {
    if (typeof psDays.start !== "number") psDays.start = dayNumber();
    dev["farm_days/days"] = Math.max(0, dayNumber() - psDays.start);
}
defineRule("farm_days_apply", {
    whenChanged: "farm_days/apply",
    then: function () {
        var n = dev["farm_days/input"];
        if (typeof n === "number" && isFinite(n) && n >= 0 && n <= 100 && Math.floor(n) === n) {
            psDays.start = dayNumber() - n; updateDays(); log.info("Дни установлены: {}", n);
        }
    }
});
defineRule("farm_days_reset", {
    whenChanged: "farm_days/reset",
    then: function () { psDays.start = dayNumber(); updateDays(); log.info("Сброс дней"); }
});
setInterval(updateDays, 1000);
```

Ввод ограничен 0–100; дальнейший рост счётчика не ограничен. Если Модуль А требует потолок 100, добавьте ограничение при выводе. Настройте правильный часовой пояс контроллера. Изменение системного времени может изменить расчёт.

`log.info` — диагностический журнал, а не полный конкурсный журнал. Встроенная History предназначена для истории измерений (настройте сбор нужных контролов через штатный сервис). Для задания отдельно нужны структурированные записи дата/время, тип, объект, значение, инициатор, статус, постоянное хранение, фильтры, CSV/XLSX. Не считайте системные логи или History автоматически равнозначными такому журналу. Реализация отдельного хранилища и экспорта зависит от доступных штатных сервисов и версии ПО.

## 10. Собираем панель задания

| Виджет | Контролы / содержание |
|---|---|
| Среда | temp, humidity, co2, level, ph, ec, alarm, clock |
| Раствор | ph_min, ph_max, dose_ml, mix_btn, drain_btn, stop, stage |
| Режим | auto, pump_request, pump, feed, drain |
| Досветка | light1, light2, light3 |
| Уставки | t_min, t_max; добавить остальные диапазоны |
| Дни | farm_days/days, input, apply, reset |

Для красивой мнемосхемы используйте графическую панель SVG: создайте фон и элементы с идентификаторами, загрузите SVG в редактор графической панели и привяжите элементы к MQTT-контролам. Это не произвольная HTML-страница; доступные действия зависят от версии редактора.

## 11. Переход к реальному оборудованию

В Devices найдите точные пути каналов. Например, `dev["wb-mr6c_10/K1"]` — условный путь, а не универсальный адрес. Чтение датчика и управление реле выполняются через `dev`, драйверы сами обслуживают Modbus. Сначала проверяйте чтение, затем ненагруженное реле. Не создавайте конкурирующие правила управления одним выходом.

Для итогового задания ещё необходимо:

- Вынести все диапазоны и расписания в редактируемые, сохраняемые настройки; добавить независимый ручной режим проверки всех каналов через общий арбитр команд.
- Реализовать фактическое управление микроклиматом, отображение следующего полива, цикла день–ночь, проверку технологических карт и выбор культуры/недели.
- Добавить достоверность и свежесть измерений, безопасный старт, аппаратные блокировки, подтверждение команд и полноценный журнал.
- Предусмотреть ограничение доступа: прямое управление физическими реле из Devices не должно обходить защиту. Аппаратная блокировка насоса должна действовать независимо от ПО.
- Для Nextion выделить отдельный RS-485-порт и реализовать драйвер его UART-протокола. Штатный редактор правил сам по себе не превращает Nextion в Modbus-устройство.

## 12. Диагностика

| Проблема | Проверка |
|---|---|
| Нет виртуального устройства | Сохранён ли файл, включён ли он, нет ли ошибок JS и конфликта ID |
| Кнопка не работает | Тип pushbutton, правильный путь в whenChanged |
| Виджет не показывает число | Выбран ли нужный device/control |
| Правило не выполняется | Проверить диагностические сообщения, условия запуска и права |
| Расписание сдвинуто | Системные часы и часовой пояс WB8 |
| Насос не запускается в демо | level_ok, уровень >=20, режим, Stop и состояние процесса |
| Значение меняется само | Конкурирующие правила или расписание |

## Документация

- [Штатный WebUI](https://wiki.wirenboard.com/wiki/Wiren_Board_Web_Interface)
- [Движок wb-rules](https://wiki.wirenboard.com/wiki/Wb-rules)
- [Полное описание API wb-rules](https://github.com/wirenboard/wb-rules)
- [Примеры правил](https://wiki.wirenboard.com/wiki/Rule_Examples)
- [JSON Editor для конфигурации правил](https://wiki.wirenboard.com/wiki/Usage-Guide-JSON-Editor)

**Границы примера:** учебная симуляция, не готовая промышленная программа. Уставки и расписания приведены для демонстрации, не взяты из Модуля А. Физические испытания на WB8 не проводились. Примеры не требуют Flask и не изменяют ранее созданные Python-проекты.
