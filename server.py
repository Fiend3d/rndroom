from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
import requests
import threading
import time
from random import randint


app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'  # Replace with your own secret key

socketio = SocketIO(app)

teapot_connected = False
teapot_temperature = 34
teapot_state = 0


def loop_in_thread():
    global teapot_connected
    global teapot_temperature
    global teapot_state

    while True:
        time.sleep(5)
        try:
            response = requests.get("http://127.0.0.1:5001/teapot_connected")
            teapot_connected = response.json().get("connected")
            teapot_temperature = response.json().get("temperature")
            teapot_state = response.json().get("state")
        except Exception as e:
            teapot_connected = False


t = threading.Thread(target=loop_in_thread)
t.start()


@app.route("/")
def index():
    if teapot_state:
        return render_template("index.html", teapot_state="<b style='color:red;'>включён</b>", teapot_temperature=teapot_temperature)
    else:
        return render_template("index.html", teapot_state="<b style='color:green;'>выключен</b>", teapot_temperature=teapot_temperature)


@socketio.on('connect')
def handle_connect():
    print("Connected", request.sid) 


@socketio.on('disconnect')
def handle_disconnect():
    print("Disconnected", request.sid)


@socketio.on('message')
def handle_message(data):
    print('Received message:', data)
    #socketio.emit('response', 'Server received your message: ' + data)
    if data == "status":
        socketio.emit('message', {'connected':teapot_connected, 'temperature': teapot_temperature, 'state':teapot_state}, to=request.sid)
    elif data == "turn_on":
        response = requests.get("http://127.0.0.1:5001/teapot_turn_on")
        print(response.json().get("teapot_turn_on"))
    elif data == "turn_off":
        response = requests.get("http://127.0.0.1:5001/teapot_turn_off")
        print(response.json().get("teapot_turn_off"))


socketio.run(app, host='10.0.6.142', port=5000)