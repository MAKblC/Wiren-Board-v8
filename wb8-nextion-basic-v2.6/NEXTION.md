# Nextion Editor: одна страница

Создать проект NX3224K028 Enhanced, горизонтальный экран 320×240, страницу `page0`. Создать и импортировать ASCII-шрифт (например 16 px), назначить всем текстовым и числовым компонентам. Координаты примерные.

| Тип | objname | x,y,w,h | Начальное значение |
|---|---|---|---|
| Text | tTitle | 10,5,300,25 | NEXTION TEST |
| Text | tTime | 10,35,300,30 | --:--:-- |
| Text | tTemp | 10,70,300,30 | -- C |
| Text | tLabel | 10,105,145,35 | Count |
| Number | nCount | 160,105,150,35 | 0 |
| Button | bCount | 10,145,300,45 | COUNT |
| Text | tLink | 10,200,300,30 | OFFLINE |
| Variable (numeric) | vaAge | invisible | 4 |
| Variable (numeric) | vaClick | invisible | 0 |
| Timer | tmPoll | invisible | tim=1000, en=1 |

У Text задать txt_maxl не менее 20, кроме tTitle (не менее 30). Не включать Send Component ID у кнопок. Для этой одной страницы все переменные могут быть локальными.

### page0 — Postinitialize Event
```
bkcmd=0
vaAge.val=4
vaClick.val=0
tLink.txt="OFFLINE"
tLink.pco=63488
```

### bCount — Touch Release Event
```
if(vaAge.val<4)
{
  vaClick.val=1
}
```

### tmPoll — Timer Event
```
if(vaAge.val<5)
{
  vaAge.val=vaAge.val+1
}
if(vaAge.val>=4)
{
  tLink.txt="OFFLINE"
  tLink.pco=63488
}
if(vaClick.val==1&&vaAge.val<4)
{
  printh 42 FF FF FF
  vaClick.val=0
}else
{
  vaClick.val=0
  printh 50 FF FF FF
}
```

Опрос `50 FF FF FF` (ASCII P), кнопка `42 FF FF FF` (ASCII B). Один пакет в секунду, поэтому нет спонтанных передач кнопкой во время ответа WB. Контроллер сбрасывает vaAge при каждом ответе. `bkcmd=0` отключает обычные подтверждения команд, но отдельные служебные пакеты могут приходить — Python их игнорирует.

Скомпилировать проект, загрузить TFT через предусмотренный производителем способ (например microSD при выключенном питании перед установкой карты), затем извлечь карту при выключенном питании. Использовать настройки скорости 9600, не включать адресный режим. Проверить экран на стенде. Скомпилированный HMI/TFT в комплект не входит.
