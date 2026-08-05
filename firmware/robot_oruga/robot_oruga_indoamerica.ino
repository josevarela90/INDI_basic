 #include <TimerOne.h>
 #include <PID_v1.h>
 
// Motores driver M1 "Derecho"
int motor1_IN1 = 14;
int motor1_IN2 = 15;
int motor1_PWM = 8;

// Motores driver M2 "Izquierdo"
int motor2_IN3 = 16; //2
int motor2_IN4 = 17;
int motor2_PWM = 9;


boolean Direction_M1; 
boolean Direction_M2;
byte PinALast_M1;
byte PinALast_M2;

// ENCODER PRIMARIO PINES
const byte pinA_M1 = 2;  // INT4 19 mega
const byte pinB_M1 = 4;  

// ENCODER SECUNDARIO PINES
const byte pinA_M2 = 3;  // INT1 3
const byte pinB_M2 = 5;  

// Definiciones para encoders
const double pi = 3.1416;
// ---- Utilidades ----
const double PI_ = 3.14159265358979323846;
int ledState = LOW;
volatile unsigned long blinkCount = 0;
long pulsos;

long pulsosM1 = 0;
long pulsosM2 = 0;

//Define SP,   CV, auxV
double VL_M1 = 0, CV_M1, v_M1 = 0;
double VL_M2 = 0, CV_M2, v_M2 = 0;

//Define Process Value
double pv_M1 = 0, pv_M2 = 0;


//double Kp_M1 = 7.5,  Ki_M1 =15,  Kd_M1 =0.1;
double Kp_M1 = 4,  Ki_M1 =12,  Kd_M1 =0.01;
double Kp_M2 = 5,   Ki_M2 =12,  Kd_M2 = 0.01;
//PID myPID_M1(&Input1, &Output1, &Setpoint1, Kp1, Ki1, Kd1, DIRECT);
PID PID_M1(&pv_M1, &CV_M1, &VL_M1, Kp_M1, Ki_M1, Kd_M1, DIRECT);
PID PID_M2(&pv_M2, &CV_M2, &VL_M2, Kp_M2, Ki_M2, Kd_M2, DIRECT);


int bx = 0;
String enc1 = "0"; String enc2 = "0";

double W_M1 = 0, W_M2 = 0;
char c;

String datos = "A0B0R";
String Recepcion = "";
int aux = 0;
String bandera;
const double Ts_ms = 100.0;   // 100 ms del TimerOne

int count = 0;
String n1, n2;
bool d1, d2;

// Leds    
int ledAmarillo = 13;

void setup() {
  // put your setup code here, to run once:
  pinMode(motor1_IN1, OUTPUT); pinMode(motor1_IN2, OUTPUT); 
  pinMode(motor2_IN3, OUTPUT); pinMode(motor2_IN4, OUTPUT);
  pinMode(ledAmarillo, OUTPUT);

  pinMode(motor1_PWM,OUTPUT);
  pinMode(motor2_PWM,OUTPUT);
  Serial.begin(115200);
  Timer1.initialize(100000); 
  Timer1.attachInterrupt(ISR_Blink);
    EncoderInit();
  interrupts();
 // PID_M1.SetSampleTime(50);
 // PID_M1.SetSampleTime(50);
  PID_M1.SetMode(AUTOMATIC);
  PID_M2.SetMode(AUTOMATIC);
  PID_M1.SetOutputLimits(0,255);
  PID_M2.SetOutputLimits(0,255);
  datos =  String('A' + enc1 + 'B' + enc2 + 'R');
}

void loop() {
  digitalWrite(ledAmarillo, ledState);

   // Preparando datos para enviar
  enc1 =  String(W_M1, 3);
  enc2 =  String(W_M2, 3);
  datos =  String('A' + enc1 + 'B' + enc2 + 'R');

    while (Serial.available() >= 1) {
    c = Serial.read();

    if (c == 'D')
    {count = 2; break;}
 
    if (c == 'F')
      {Recepcion += c; aux = 0; count = 1; break;}
    if (c == 'I')
      {Recepcion[0] = c; aux = 1;}
    if (aux == 1)
      Recepcion += c;
  }
    //Serial.println(Recepcion);
  if (count == 1) {
    int x1 = Recepcion.indexOf('B') + 1;

    n1 = Recepcion.substring(1, Recepcion.indexOf('B')); // desconactena desde la posicion 2 hasta la letra B
    n2 = Recepcion.substring(x1, Recepcion.indexOf('F')); // desconactena desde la posicion 1 hasta la 4

    v_M1 = n1.toFloat();// convierte el valor de string a entero
    v_M2 = n2.toFloat();// convierte el valor de string a entero
    Recepcion = ""; count = 0; bx = 1;
  }

   if (count == 2) {
      Serial.println(datos);
      count = 0;
      Recepcion = "";
   }


  // Adecuacion para PIDs, además de cambio de sentido de giro por disposicion de motores
if(v_M1>0){VL_M1 = v_M1;d1=true;}
 else{VL_M1=abs(v_M1);d1=false;}
 if(v_M2>0){VL_M2 = v_M2;d2=true;}
 else{VL_M2=abs(v_M2);d2=false;}
 //PID PID_M1(&pv_M1, &CV_M1, &VL_M1, Kp_M1, Ki_M1, Kd_M1, DIRECT);
 
PID_M2.Compute();
PID_M1.Compute();

M2(d2,CV_M2);
M1(d1,CV_M1);
delayMicroseconds(5);
}





void EncoderInit()
{
  pinMode(pinB_M1,INPUT);
  pinMode(pinB_M2,INPUT); 

  attachInterrupt(digitalPinToInterrupt(pinA_M1), wheelSpeed_M1, RISING);
  attachInterrupt(digitalPinToInterrupt(pinA_M2), wheelSpeed_M2, RISING);   
}

//********ENCODERS*************************
void wheelSpeed_M1() {
int Lstate = digitalRead(pinA_M1);
  if((PinALast_M1 == LOW) && Lstate==HIGH)
  {int val = digitalRead(pinB_M1);
    if(val == LOW && Direction_M1)
   {Direction_M1 = false;} //Reverse
    else if(val == HIGH && !Direction_M1)
    {Direction_M1 = true;}  //Forward
   }
    PinALast_M1 = Lstate;
   if(Direction_M1)  pulsosM1++;
    else  pulsosM1--;
}

void wheelSpeed_M2() {
int Lstate = digitalRead(pinA_M2);
  if((PinALast_M2 == LOW) && Lstate==HIGH)
  {int val = digitalRead(pinB_M2);
    if(val == LOW && Direction_M2)
   {Direction_M2 = false;} //Reverse
    else if(val == HIGH && !Direction_M2)
    {Direction_M2 = true;}  //Forward
   }
    PinALast_M2 = Lstate;
   if(Direction_M2)  pulsosM2++;
    else  pulsosM2--;
}


void M1(boolean direction,int vel)
{
 analogWrite(motor1_PWM,vel);
 if (direction ==true){
  digitalWrite(motor1_IN1,0);
  digitalWrite(motor1_IN2,1);
  Direction_M1=true;}
  else
  {digitalWrite(motor1_IN1,1);
  digitalWrite(motor1_IN2,0);
  Direction_M1=false;} 
}


void M2(boolean direction,int vel)
{
 analogWrite(motor2_PWM,vel);
 if (direction ==true){
  digitalWrite(motor2_IN3,0);
  digitalWrite(motor2_IN4,1);
  Direction_M2=true;}
  else
  {digitalWrite(motor2_IN3,1);
  digitalWrite(motor2_IN4,0);
  Direction_M2=false;} 
}


void ISR_Blink() {
  ledState = !ledState;
  W_M1 = (2 * pi * 10 * pulsosM1) / 300;
  W_M2 = (2 * pi * 10 * pulsosM2) / 300;


  pv_M1 = abs(W_M1);
  pv_M2 = abs(W_M2);


  pulsosM1 = 0; 
  pulsosM2 = 0;


}
