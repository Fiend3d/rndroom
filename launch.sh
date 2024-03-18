#!/bin/bash

pause(){
 read -n1 -rsp $'Press any key to close the terminal...\n'
}

echo Launching servers...

echo Launching temperature sensors...
lxterminal -e "python /home/pi/projects/rndroom/temp_connect/temp.py" &
sleep 5s
echo Done

echo Launching bluetooth client...
lxterminal -e "python /home/pi/projects/rndroom/bluetooth_connect/teapot.py" &
sleep 10s
echo Done

echo Launching web server...
lxterminal -e "/home/pi/projects/rndroom/run_server.sh" &
sleep 5s
echo Done

pause
