import json
from pathlib import Path
from threading import Lock
from flask import Flask, jsonify, request, render_template

ROOT = Path(__file__).resolve().parent
SENSORS = {'temperature':24.5,'humidity':65,'water_temperature':22.1,'ph':6.2,'ec':1.8,'water_level':75}
DEVICES = ('pump','light','fan','aerator')

def create_app(config=None, hardware=None):
    cfg = config if config is not None else json.loads((ROOT/'config.json').read_text())
    simulation = cfg['simulation']
    if not simulation and hardware is None:
        from mqtt_driver import Hardware
        hardware = Hardware(cfg)
        hardware.start()
    app = Flask(__name__)
    lock = Lock()
    states = dict.fromkeys(DEVICES, False)

    @app.get('/')
    def index():
        return render_template('index.html')

    @app.get('/api/status')
    def status():
        with lock:
            if simulation:
                return jsonify(sensors=SENSORS, actuators=states, simulation=True, connected=True)
            return jsonify(sensors={k:hardware.read(k) for k in SENSORS},
                           actuators={k:hardware.read_switch(k) for k in DEVICES},
                           simulation=False, connected=hardware.is_connected())

    @app.post('/api/control')
    def control():
        # JSON only; reject cross-origin browser commands.
        if request.headers.get('Origin') not in (None, request.host_url.rstrip('/')):
            return jsonify(error='Origin rejected'), 403
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error='JSON object required'), 400
        device, state = data.get('device'), data.get('state')
        if not isinstance(device,str) or device not in DEVICES or type(state) is not bool:
            return jsonify(error='Invalid device or state'), 400
        with lock:
            if simulation:
                states[device] = state
                return jsonify(accepted=True), 200
            if not cfg.get('allow_hardware_control', False):
                return jsonify(error='Hardware control disabled'), 403
            if not hardware.write(device,state):
                return jsonify(error='MQTT unavailable or channel not ready'), 503
        return jsonify(accepted=True), 202
    return app

if __name__ == '__main__':
    from waitress import serve
    cfg = json.loads((ROOT/'config.json').read_text())
    if not cfg['simulation'] and cfg['host'] != '127.0.0.1':
        raise SystemExit('Hardware mode requires loopback; use SSH tunnel or a secured proxy')
    serve(create_app(cfg), host=cfg['host'], port=cfg['port'])
