import time
import sys
from flask import Flask, jsonify
import threading
import socket
import platform

import board
import adafruit_dht

sensor_temp = 20.0
sensor_hum = 50.0

sensor = adafruit_dht.DHT11(board.D4)


def loop_in_thread():
    print('loop_in_thread')
    global sensor_temp
    global sensor_hum
    global connection_event
    
    once = True

    while True:
        try:
            sensor_temp = sensor.temperature
            sensor_hum = sensor.humidity
            print("Temp={0:0.1f}ºC, Humidity={1:0.1f}%".format(sensor_temp, sensor_hum))
            if once:
                connection_event.set()
                once = False
        except RuntimeError as error:
            # Errors happen fairly often, DHT's are hard to read, just keep going
            print(error.args[0])
            time.sleep(2.0)
            continue
        except Exception as error:
            sensor.exit()
            raise error

        time.sleep(3.0)


connection_event = threading.Event()
t = threading.Thread(target=loop_in_thread)
t.start()

connection_event.wait()

app = Flask(__name__)
 
@app.route("/sensor_connected", methods=['GET'])
def teapot_connected_microservice():
    message = {"temperature": sensor_temp, "humidity": sensor_hum}
    return jsonify(message)


if __name__ == "__main__":
    app.run(port=5002)
