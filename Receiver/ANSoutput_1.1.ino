/*
 * ANSoutput_1.1 — ASHERAH reactor power indicator
 *
 * Reads newline-terminated ASCII floats over the serial port (written by
 * datastream.py) and drives two LEDs based on whether the value is above
 * or below 100%.
 *
 * Wiring:
 *   - Red LED   to digital pin 5 (through a current-limiting resistor)
 *   - Green LED to digital pin 4 (through a current-limiting resistor)
 *   - Both LED cathodes to GND
 *
 * Behavior:
 *   - currentPower > 100  →  red ON,  green OFF
 *   - otherwise           →  red OFF, green ON
 *
 * Serial configuration:
 *   - Baud rate: 115200 (set in setup(), must match BAUD_RATE in
 *     datastream.py)
 *   - Data format: ASCII decimal number, one per line, terminated by \n
 *
 * Note: The threshold is currently hardcoded as 100. To change it, edit
 * the comparison inside loop().
 *
 * Developed independently of pi_receiver.py. The two receivers are not
 * yet aligned; unification is planned for the alpha prototype phase.
 */

const int redLight = 5;
const int greenLight = 4;
float currentPower = 0;

void setup() {
  pinMode(redLight, OUTPUT);
  pinMode(greenLight, OUTPUT);
  Serial.begin(115200); //must match the BAUD rate in the datastream.py file
}

void loop() {
  //look at incoming data and perform logic
  if (Serial.available() > 0) {
    currentPower = Serial.parseFloat();  //receives the Rx Power Percentage float value
      //light red on Rx power over 100%
      if (currentPower > 100) {
        digitalWrite(redLight, HIGH);
        digitalWrite(greenLight, LOW);
       

      }else{//light green on Rx power under 100% 
        digitalWrite(greenLight, HIGH);
        digitalWrite(redLight, LOW);

      }
  }
}