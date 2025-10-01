import asyncio
from bleak import BleakClient
from enum import Enum
import time
import sys
from flask import Flask, jsonify
import threading
import socket
import platform


teapot_connected = False

teapot_turn_on = False
teapot_turn_off = False

class Method(Enum):
    AUTH = 255
    VERSION = 1
    TIME_SYNC = 110
    STAT_WATTS = 71
    STAT_TIMES = 80
    GET_MODE = 6
    SET_MODE = 5
    RUN = 3
    STOP = 4
    STANDBY_COLOR = 55
    SET_PALETTE = 50
    GET_PALETTE = 51

class State(Enum):
    STOPPED = 0
    RUNNING = 2

teapot_temperature = 88
teapot_state = 0

address = "CF:04:CC:4A:EF:CD"
UUID_TX = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
UUID_RX = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"
key=b'\xff\xff\xff\xff\xff\xff\xff\xff'

_iter = 0
def iterate():
    global _iter
    iter = (_iter + 1) % 256


def rx_callback(sender, data):
    global teapot_temperature
    global teapot_state
    print(f"Received (full): {' '.join([f'{c:02x}' for c in data])}")

    method = Method(data[2])
    if method == Method.GET_MODE:
        teapot_temperature = data[8]
        state = State(data[11])
        if state == State.STOPPED:
            teapot_state = 0
        else:
            teapot_state = 1

        print("Temperature", teapot_temperature)
        print("State", teapot_state)


async def write_cmd(method, post_cmd, client):
    cmd = bytearray(b'\x55')
    cmd.extend(_iter.to_bytes(1, byteorder='little'))
    iterate()
    cmd.extend(method.value.to_bytes(1, byteorder='little'))
    if post_cmd:
        cmd.extend(post_cmd)
    cmd.extend(b'\xaa')
    await client.write_gatt_char(UUID_TX, cmd)
    print("write_cmd", method)
    await asyncio.sleep(2)


def disconnected_callback(client):
    print("disconnected_callback")
    global teapot_connected
    teapot_connected = False


async def connect(address):
    global teapot_connected
    global teapot_turn_on
    global teapot_turn_off

    global connection_event

    client = BleakClient(address, disconnected_callback=disconnected_callback)
    await asyncio.wait_for(
        # Bluez connection timeout is not working actually
        client.connect(timeout=10),
        timeout=10
    )
    print("Connected")
    teapot_connected = True

    await write_cmd(Method.AUTH, key, client)

    await client.start_notify(UUID_RX, rx_callback)
    print("Subscribed")

    count = 0
    once = True

    while True:
        count += 1
        await asyncio.sleep(1)

        if once:
            print("Setting the event")
            once = False
            connection_event.set()

        if client.is_connected == False:
            print("Disconnected")
            break
        if teapot_connected == False:
            print("Disconnected")
            break

        if count == 6:
            count = 0
            await write_cmd(Method.GET_MODE, None, client)

        if teapot_turn_on:
            await write_cmd(Method.RUN, None, client)
            teapot_turn_on = False
            teapot_turn_off = False
        if teapot_turn_off:
            await write_cmd(Method.STOP, None, client)
            teapot_turn_on = False
            teapot_turn_off = False


def loop_in_thread():
    print('loop_in_thread')

    while True:
        try:
            asyncio.run(connect(address))
        except KeyboardInterrupt:
            print('Interrupted')
            sys.exit(130)
        except Exception as e:
            print("Failed to connect:", e)
        time.sleep(5)


connection_event = threading.Event()
t = threading.Thread(target=loop_in_thread)
t.start()

connection_event.wait()

app = Flask(__name__)
 
@app.route("/teapot_connected", methods=['GET'])
def teapot_connected_microservice():
    global teapot_connected
    global teapot_temperature
    global teapot_state
    message = {"connected": teapot_connected, "temperature": teapot_temperature, "state": teapot_state}
    return jsonify(message)

@app.route("/teapot_turn_on", methods=['GET'])
def teapot_turn_on_microservice():
    global teapot_turn_on
    teapot_turn_on = True
    message = {"teapot_turn_on": True}
    return jsonify(message)
 
@app.route("/teapot_turn_off", methods=['GET'])
def teapot_turn_off_microservice():
    global teapot_turn_off
    teapot_turn_off = True
    message = {"teapot_turn_off": True}
    return jsonify(message)

if __name__ == "__main__":
    #app.run(port=5001)
    if platform.system() == "Windows":
        app.run(host=socket.gethostname(), port=5001)
    else:
        app.run(host="10.0.5.252", port=5001)
