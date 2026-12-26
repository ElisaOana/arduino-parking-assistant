#include <Wire.h>
#include <hd44780.h>
#include <hd44780ioClass/hd44780_I2Cexp.h>

// LCD I2C cu auto-detect (merge cu adaptoare PCF8574 variate)
hd44780_I2Cexp lcd;

// DEFINIRE PINI I/O
// HC-SR04: TRIG = pin de iesire (trimite impuls ultrasonic), ECHO = pin de intrare (primeste durata ecoului)
#define TRIG_PIN 12
#define ECHO_PIN 13

// LED-uri pentru semnalizare pe zone de distanta
#define LED_GREEN  2
#define LED_YELLOW 4
#define LED_RED    6

// Buzzer pentru avertizare sonoră
#define BUZZER     9

// PRAGURI DISTANTA (cm)
// in functie de distanta masurata, aprindem LED-ul corespunzator
// Daca intram sub DIST_RED, intra „alerta” (clipire + beep)
#define DIST_GREEN  100
#define DIST_YELLOW 60   // (il pastram, dar logica e pe verde/rosu + hysteresis)
#define DIST_RED    40   // sub 40 cm începe alerta

// HYSTERESIS (cm) - evita “joaca” la trecerea dintre zone
#define HYST 5
int zone = 0; // 0=verde, 1=galben, 2=alerta

// VARIABILE PENTRU ALERTA
// lastBlink: momentul ultimei comutari (pentru clipire fara delay())
// alertState: ON/OFF pentru LED rosu si buzzer
unsigned long lastBlink = 0;
bool alertState = false;

// VARIABILA PENTRU LCD
// lastLcd: actualizam afisajul la intervale (nu la fiecare loop) ca sa fie stabil si rapid
unsigned long lastLcd = 0;

// FUNCTIE: CITIRE DISTANTA (cm)
// Trimite un impuls pe TRIG si masoara durata semnalului ECHO.
// Returneaza:
//   - distanta in cm (aprox)
//   - -1 daca nu primeste ecou (timeout / nu detecteaza corect)
long readDistance() {
  // Asiguram TRIG LOW înainte de impuls (stare stabila)
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);

  // Impulsul de trigger: HIGH ~10 microsecunde (conform HC-SR04)
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  // Masuram cat timp ramane ECHO pe HIGH.
  // Timeout 30000 microsecunde (~30ms) => pana la ~5m, previne blocarea
  long duration = pulseIn(ECHO_PIN, HIGH, 30000);
  if (duration == 0) return -1; // nu a venit ecou in timp util

  // Conversie durată (microsecunde) -> distanta (cm)
  // Formula uzuala: dist_cm ≈ duration / 58
  return duration / 58;
}

// CITIRE STABILA: mediana din 5 masuratori (reduce sariturile)
long readDistanceStable() {
  long v[5];
  int n = 0;

  for (int i = 0; i < 5; i++) {
    long x = readDistance();
    if (x > 0) v[n++] = x;
    delay(20);
  }
  if (n < 3) return -1;

  // sortare
  for (int i = 0; i < n - 1; i++)
    for (int j = i + 1; j < n; j++)
      if (v[j] < v[i]) {
        long t = v[i];
        v[i] = v[j];
        v[j] = t;
      }

  return v[n / 2];   // MEDIANA
}

// SETUP: CONFIGURARE PINI
void setup() {
  // HC-SR04
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);

  // Iesiri pentru LED-uri si buzzer
  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_YELLOW, OUTPUT);
  pinMode(LED_RED, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  // LCD: initializare (16x2 confirmat de diag la tine)
  lcd.begin(16, 2);
  lcd.backlight();
  lcd.clear();

  // Mesaj de start
  lcd.setCursor(0, 0);
  lcd.print("Sistem pornit");
  lcd.setCursor(0, 1);
  lcd.print("Initializare");
  delay(800);
  lcd.clear();
}

// LOOP: LOGICA PRINCIPALA
void loop() {
  long d = readDistanceStable();      // distanta curenta in cm (sau -1)
  unsigned long now = millis();       // timp curent (pentru temporizare fara delay)

  // Daca nu se poate citi distanta (timeout), resetam iesirile si afisam eroare
  if (d < 0) {
    digitalWrite(LED_GREEN, LOW);
    digitalWrite(LED_YELLOW, LOW);
    digitalWrite(LED_RED, LOW);
    digitalWrite(BUZZER, LOW);

    // Actualizare LCD rar (ca sa nu “flicker”)
    if (now - lastLcd >= 250) {
      lastLcd = now;
      lcd.setCursor(0, 0);
      lcd.print("Dist: --- cm    ");
      lcd.setCursor(0, 1);
      lcd.print("Eroare senzor   ");
    }
    return;
  }

  // ===== ACTUALIZARE ZONA CU HYSTERESIS =====
  // Trecere verde -> galben doar sub (100 - HYST)
  // Revenire galben -> verde doar peste (100 + HYST)
  // Trecere galben -> alerta doar sub (40 - HYST)
  // Revenire alerta -> galben doar peste (40 + HYST)
  if (zone == 0) { // verde
    if (d < DIST_GREEN - HYST) zone = 1;
  }
  else if (zone == 1) { // galben
    if (d > DIST_GREEN + HYST) zone = 0;
    else if (d < DIST_RED - HYST) zone = 2;
  }
  else { // alerta
    if (d > DIST_RED + HYST) zone = 1;
  }

  // ===== COMANDA LED-URI + BUZZER =====
  if (zone == 0) {
    // ZONA VERDE: departe
    digitalWrite(LED_GREEN, HIGH);
    digitalWrite(LED_YELLOW, LOW);
    digitalWrite(LED_RED, LOW);
    digitalWrite(BUZZER, LOW);
    alertState = false;
    noTone(BUZZER);
  }
  else if (zone == 1) {
    // ZONA GALBENA: un singur bip la intrare
    digitalWrite(LED_GREEN, LOW);
    digitalWrite(LED_YELLOW, HIGH);
    digitalWrite(LED_RED, LOW);

    // bip doar o singura data
    if (!alertState) {
      tone(BUZZER, 1200, 120);
      alertState = true;
    }
}
else {
    // ALERTA ROSIE: beep mai placut
    digitalWrite(LED_GREEN, LOW);
    digitalWrite(LED_YELLOW, LOW);

    int interval = map(d, 40, 5, 400, 120);
    interval = constrain(interval, 120, 400);

    if (now - lastBlink >= (unsigned long)interval) {
      lastBlink = now;

      alertState = !alertState;

      digitalWrite(LED_RED, alertState);

      if (alertState) {
        tone(BUZZER, 1800); // sunet mai subtire
      } else {
        noTone(BUZZER);
      }
    }
}
  // ===== AFISARE PE LCD =====
  // Actualizam afisajul la 250ms ca sa fie stabil
  if (now - lastLcd >= 250) {
    lastLcd = now;

    lcd.setCursor(0, 0);
    lcd.print("Dist: ");
    lcd.print(d);
    lcd.print(" cm   ");  // spatii ca sa stearga restul

    lcd.setCursor(0, 1);
   if (zone == 0) {
  lcd.print("SIGUR          ");
} else if (zone == 1) {
  lcd.print("ATENTIE        ");
} else {
  lcd.print("PERICOL        ");
}
  }
}
