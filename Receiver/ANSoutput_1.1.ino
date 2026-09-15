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
