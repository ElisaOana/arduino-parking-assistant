# Arduino Parking Assistant

An ultrasonic parking prototype with three distance zones, a buzzer and a 16×2 display. A separate Python simulator lets you explore the interface without hardware.

## Demos

[Watch the parking test with sound (MP4, 12 seconds)](./parking.mp4)

The buzzer beeps faster as the car approaches the sensor.

![Simulator changing from green to yellow to red as distance decreases](./simulator.gif)

*Simulator playback at 1.65× speed.*

## Try the simulator

With Python 3 and Tkinter installed, run these commands from the repository root:

    python -m pip install -r simulator/requirements.txt
    python simulator/main.py

Select **Porneste demo** to start a simulated sequence or move the distance slider manually. You can search the reading history and export it as TXT or XLSX. Sound uses winsound on Windows. The Romanian interface uses simulated readings and does not connect to the Arduino.

## Build the prototype

Open **parking_assistant/parking_assistant.ino** in Arduino IDE. Install **hd44780** by Bill Perry through Library Manager. Select your board and port before uploading.

| Part | Arduino Uno connection |
| --- | --- |
| HC-SR04 | TRIG D12, ECHO D13 |
| Green, yellow and red LEDs | D2, D4 and D6 respectively, each with a series resistor |
| Buzzer signal | D9 |
| I²C LCD | SDA A4, SCL A5 |

The sketch filters ultrasonic readings and uses a 5 cm hysteresis band around 100 cm and 40 cm. Approaching an obstacle from the green zone, the indicator changes to yellow below 95 cm and red below 35 cm. Moving away, it returns to yellow above 45 cm and green above 105 cm.

Designed for tabletop demonstrations. Do not rely on it for vehicle manoeuvres.

