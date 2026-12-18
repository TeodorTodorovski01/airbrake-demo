// Alasvers airbrake demo: drives the airbrake servo from the PC simulation.
// Mechanism: the servo turns a spiral cam that pushes 4 plates straight out of the body (like CDs).
// Archimedean spiral -> plate travel is linear in servo angle, so % maps linearly to degrees.
// Protocol (115200 baud, newline-terminated):
//   PC -> Arduino  "B<0-100>"  brake opening in percent
//   PC -> Arduino  "?"         ping, answers "READY airbrake v1"
//   Arduino -> PC  "P<0-100>"  current servo position, sent after every command
// Safety: no command for TIMEOUT_MS -> brakes close. Optional arm switch.
#include <Servo.h>

const int SERVO_PIN = 9;
const int ARM_PIN = 2;                  // switch to GND = armed
const bool REQUIRE_ARM = false;         // set true once the arm switch is wired
const int CLOSED_DEG = 0;               // CALIBRATE: plates fully in. Do it with the cam unhooked!
const int OPEN_DEG = 100;               // CALIBRATE: flaps fully out (end of the spiral slots, 100 deg in the CAD)
const float MAX_PCT_PER_S = 250.0;      // fastest travel: closed -> open in 0.4 s
const unsigned long TIMEOUT_MS = 1000;

Servo servo;
float pos = 0;                          // %
int target = 0;                         // %
unsigned long lastCmd = 0, lastStep = 0;
char buf[16];
byte n = 0;

void handle(const char *s) {
  if (s[0] == 'B') {
    target = constrain(atoi(s + 1), 0, 100);
    lastCmd = millis();
    Serial.print('P');
    Serial.println((int)(pos + 0.5));
  } else if (s[0] == '?') {
    Serial.println("READY airbrake v1");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(ARM_PIN, INPUT_PULLUP);
  pinMode(LED_BUILTIN, OUTPUT);
  servo.attach(SERVO_PIN);
  servo.write(CLOSED_DEG);
  lastStep = millis();
  Serial.println("READY airbrake v1");
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (n) { buf[n] = 0; handle(buf); n = 0; }
    } else if (n < sizeof(buf) - 1) {
      buf[n++] = c;
    }
  }
  unsigned long now = millis();
  bool armed = !REQUIRE_ARM || digitalRead(ARM_PIN) == LOW;
  int goal = (armed && lastCmd && now - lastCmd < TIMEOUT_MS) ? target : 0;
  float step = MAX_PCT_PER_S * (now - lastStep) / 1000.0;
  lastStep = now;
  pos += constrain(goal - pos, -step, step);
  servo.write(CLOSED_DEG + (OPEN_DEG - CLOSED_DEG) * pos / 100.0);
  digitalWrite(LED_BUILTIN, pos > 1);   // LED on = brakes open
}
