/*
  Кнопка с подсветкой для спектакля (Wemos D1 mini, ESP8266).

  Выводы:
    D5 (GPIO14)  кнопка: один контакт на D5, второй на GND, внутренняя подтяжка
    D6 (GPIO12)  индикатор: плюс на D6, минус на GND (резистор внутри индикатора)
    D1 (GPIO5)   лента через MOSFET (ШИМ)
    D2 (GPIO4)   лента через MOSFET (ШИМ), тот же уровень, что и на D1

  Поведение:
    каждое нажатие переключает состояние: ВКЛ <-> ВЫКЛ.
    Лента и индикатор включаются и выключаются вместе.

  Тест при старте: если кнопка зажата при включении питания, запускается тест
    (лента и индикатор мигают 3 раза, в Serial выводятся события).

  Монитор порта: 115200 бод.
*/

const uint8_t BTN_PIN   = D5;   // GPIO14
const uint8_t IND_PIN   = D6;   // GPIO12
const uint8_t STRIP_A   = D1;   // GPIO5
const uint8_t STRIP_B   = D2;   // GPIO4

// Яркость ленты 0..1023. Меньше значение -> меньше ток и нагрев.
const uint16_t STRIP_LEVEL = 800;

const unsigned long DEBOUNCE_MS = 40;

bool isOn = false;
bool lastReading = HIGH;       // HIGH = не нажата (подтяжка)
bool stableState = HIGH;
unsigned long lastChange = 0;

void setOutputs(bool on) {
  analogWrite(STRIP_A, on ? STRIP_LEVEL : 0);
  analogWrite(STRIP_B, on ? STRIP_LEVEL : 0);
  digitalWrite(IND_PIN, on ? HIGH : LOW);
}

void selfTest() {
  Serial.println("TEST: мигание ленты и индикатора x3");
  for (int i = 0; i < 3; i++) {
    setOutputs(true);
    delay(400);
    setOutputs(false);
    delay(400);
  }
  Serial.println("TEST: готово");
}

void setup() {
  Serial.begin(115200);
  delay(50);

  pinMode(BTN_PIN, INPUT_PULLUP);
  pinMode(IND_PIN, OUTPUT);
  pinMode(STRIP_A, OUTPUT);
  pinMode(STRIP_B, OUTPUT);
  setOutputs(false);

  Serial.println();
  Serial.println("Кнопка с подсветкой: старт");

  // Если кнопка нажата при старте, запускаем тест
  if (digitalRead(BTN_PIN) == LOW) {
    selfTest();
  }
  Serial.println("Состояние: ВЫКЛ. Нажмите кнопку.");
}

void loop() {
  bool reading = digitalRead(BTN_PIN);

  if (reading != lastReading) {
    lastChange = millis();
    lastReading = reading;
  }

  if ((millis() - lastChange) > DEBOUNCE_MS && reading != stableState) {
    stableState = reading;

    if (stableState == LOW) {          // нажатие (переход HIGH -> LOW)
      isOn = !isOn;
      setOutputs(isOn);
      Serial.print("Нажатие. Состояние: ");
      Serial.println(isOn ? "ВКЛ" : "ВЫКЛ");
    }
  }
}
