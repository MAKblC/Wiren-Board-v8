import csv, io, json, os, threading, time, logging
from pathlib import Path
from flask import Flask, jsonify, request, render_template, send_file
from controller import Controller, Rejected
ROOT=Path(__file__).resolve().parent
cfg=json.loads((ROOT/'config.json').read_text())

def create_app(core):
 app=Flask(__name__)
 @app.get('/')
 def index():return render_template('index.html')
 @app.get('/api/status')
 def status():return jsonify(core.snapshot())
 @app.post('/api/<path:action>')
 def command(action):
  # Refuse non-JSON and cross-origin browser submissions; still use trusted LAN/SSH only.
  if not request.is_json:return jsonify(error='JSON required'),415
  if request.headers.get('Origin') not in (None,request.host_url.rstrip('/')):return jsonify(error='Origin denied'),403
  d=request.get_json(silent=True)
  if not isinstance(d,dict):return jsonify(error='Object required'),400
  try:core.command(action,d,'web-сервер');return jsonify(ok=True)
  except Rejected as e:return jsonify(error=str(e)),400
 @app.get('/api/events')
 def events():return jsonify(events=core.events(request.args)[:500])
 @app.get('/api/events/export')
 def export():
  keys=['time','type','object','value','initiator','status'];headers=['Дата и время','Тип','Объект','Значение','Инициатор','Статус']
  def safe(v):return "'"+v if v.startswith(('=','+','-','@','\t','\r')) else v
  rows=[headers]+[[safe(str(r[k])) for k in keys] for r in core.events(request.args)]
  if request.args.get('format')=='xlsx':
   from openpyxl import Workbook
   w=Workbook(write_only=True);s=w.create_sheet('Журнал')
   for r in rows:s.append(r)
   b=io.BytesIO();w.save(b);b.seek(0);return send_file(b,download_name='events.xlsx',as_attachment=True)
  b=io.StringIO();csv.writer(b,delimiter=';').writerows(rows);return send_file(io.BytesIO(('\ufeff'+b.getvalue()).encode()),mimetype='text/csv',download_name='events.csv',as_attachment=True)
 return app

def main():
 from waitress import serve
 core=Controller(cfg,os.environ.get('HYDRO_DB',str(ROOT/'state.sqlite3')))
 if not cfg['simulation']:
  from mqtt_driver import Hardware
  core.hardware=Hardware(cfg);core.hardware.start()
 def loop():
  while True:
   try:core.tick()
   except Exception:
    logging.exception("Automation loop failed; stopping")
    try:
     with core.lock:
      if core.cfg["simulation"]:core.stop();core.state["mode"]="check"
      else:core.physical_stop()
      core.save();core.log("Авария","Автоматика","Ошибка цикла; остановка")
    except Exception:logging.exception("Stop failed: hardware watchdog required")
    time.sleep(1)
   time.sleep(.2)
 threading.Thread(target=loop,daemon=True).start()
 serve(create_app(core),host=cfg['host'],port=cfg['port'])
if __name__=='__main__':main()
