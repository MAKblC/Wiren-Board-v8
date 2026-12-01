import math
import time
from threading import RLock
import paho.mqtt.client as mqtt

class Hardware:
    def __init__(self,cfg):
        self.cfg = cfg
        self.sensors = cfg['sensors']
        self.actuators = cfg['actuators']
        self.topics = {t for t in [*self.sensors.values(), *self.actuators.values()] if t}
        self.values = {}
        self.errors = {}
        self.connected = False
        self.lock = RLock()
        kwargs = {'client_id':'hydroponics_web'}
        if hasattr(mqtt,'CallbackAPIVersion'):
            kwargs['callback_api_version'] = mqtt.CallbackAPIVersion.VERSION1
        self.client = mqtt.Client(**kwargs)
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message

    def start(self):
        self.client.connect_async(self.cfg['mqtt_host'],self.cfg['mqtt_port'],60)
        self.client.loop_start()

    def on_connect(self,client,userdata,flags,rc):
        with self.lock:
            self.connected = rc == 0
            self.values.clear()
            self.errors.clear()
        if rc == 0:
            for topic in self.topics:
                client.subscribe(topic)
                client.subscribe(topic+'/meta/error')

    def on_disconnect(self,client,userdata,rc):
        with self.lock:
            self.connected = False
            self.values.clear()
            self.errors.clear()

    def on_message(self,client,userdata,msg):
        with self.lock:
            if msg.topic.endswith('/meta/error'):
                self.errors[msg.topic[:-11]] = bool(msg.payload.strip())
                return
            try:
                value = float(msg.payload.decode())
                if not math.isfinite(value):
                    raise ValueError()
                self.values[msg.topic] = (value,time.monotonic() if not msg.retain else float('-inf'))
            except (ValueError,UnicodeError):
                self.values.pop(msg.topic,None)

    def is_connected(self):
        with self.lock:
            return self.connected

    def _read(self,topic,timeout=None):
        with self.lock:
            if not self.connected or self.errors.get(topic) or topic not in self.values:
                return None
            value,stamp = self.values[topic]
            if timeout is not None and time.monotonic()-stamp > timeout:
                return None
            return value

    def read(self,name):
        return self._read(self.sensors.get(name),self.cfg['sensor_timeout_seconds'])

    def read_switch(self,name):
        value = self._read(self.actuators.get(name),self.cfg.get('relay_timeout_seconds',60))
        return bool(value) if value in (0,1) else None

    def write(self,name,state):
        topic = self.actuators.get(name)
        with self.lock:
            if not self.connected or not topic or (state and self.read_switch(name) is None):
                return False
            result = self.client.publish(topic+'/on','1' if state else '0',qos=0,retain=False)
            return result.rc == mqtt.MQTT_ERR_SUCCESS
