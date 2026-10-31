/*
 * DT-Node V1.0 - 结构健康监测数字孪生微振传感节点
 * 适用平台：Wokwi 仿真平台 & 物理 ESP32 实物开发板
 * 
 * 功能：
 * 1. 自动连接 Wi-Fi 网络 (在 Wokwi 中使用 "Wokwi-GUEST")
 * 2. 初始化 I2C 总线并配置 MPU6050 加速度计 (量程 +-2G, 滤波 21Hz)
 * 3. 50Hz/100Hz 高频连续采样三轴加速度 (ax, ay, az) 与微倾角
 * 4. 封装成数字孪生系统标准 JSON 遥测报文并高速广播
 */

#include <WiFi.h>
#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>

// Wi-Fi 配置 (Wokwi 虚拟 Wi-Fi 无需密码；若是实物可改为实验室热点)
const char* ssid = "Wokwi-GUEST";
const char* password = "";

// 传感器与状态指示灯引脚
#define PIN_LED_LINK 2
Adafruit_MPU6050 mpu;

// 遥测采样周期控制 (20ms = 50Hz, 10ms = 100Hz)
const unsigned long SAMPLE_INTERVAL_MS = 20;
unsigned long lastSampleTime = 0;
unsigned long packetIndex = 0;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED_LINK, OUTPUT);
  digitalWrite(PIN_LED_LINK, LOW);

  delay(500);
  Serial.println("\n==========================================");
  Serial.println("  🏗️ DT-Node V1.0 数字孪生传感节点初始化");
  Serial.println("==========================================");

  // 1. 初始化 I2C 总线 (ESP32 标准引脚：SDA=GPIO21, SCL=GPIO22)
  Wire.begin(21, 22);

  if (!mpu.begin()) {
    Serial.println("❌ 错误：未检测到 MPU6050 传感器，请检查线路！");
    while (1) {
      digitalWrite(PIN_LED_LINK, !digitalRead(PIN_LED_LINK));
      delay(200);
    }
  }
  Serial.println("✅ MPU6050 传感器初始化成功！");

  // 配置传感器：结构微震监测需要最高灵敏度
  mpu.setAccelerometerRange(MPU6050_RANGE_2_G);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);

  // 2. 连接 Wi-Fi 网络
  Serial.print("🌐 正在连接 Wi-Fi: ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);

  int retryCount = 0;
  while (WiFi.status() != WL_CONNECTED && retryCount < 20) {
    delay(250);
    Serial.print(".");
    digitalWrite(PIN_LED_LINK, !digitalRead(PIN_LED_LINK));
    retryCount++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    digitalWrite(PIN_LED_LINK, HIGH); // 联网成功常亮
    Serial.println("\n🎉 Wi-Fi 连接成功！");
    Serial.print("📡 本地 IP 地址: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\n⚠️ Wi-Fi 连接超时，自动降级为离线串口广播模式！");
  }

  Serial.println("🚀 遥测流就绪，开始向数字孪生系统广播数据...\n");
}

void loop() {
  unsigned long currentMillis = millis();

  // 精准定时采样
  if (currentMillis - lastSampleTime >= SAMPLE_INTERVAL_MS) {
    lastSampleTime = currentMillis;
    packetIndex++;

    sensors_event_t a, g, temp;
    mpu.getEvent(&a, &g, &temp);

    // 计算合成水平振动与微倾角 (单位: 度)
    float pitch = atan2(-a.acceleration.x, sqrt(a.acceleration.y * a.acceleration.y + a.acceleration.z * a.acceleration.z)) * 180.0 / PI;
    float roll  = atan2(a.acceleration.y, a.acceleration.z) * 180.0 / PI;

    // 格式化为符合平台规范的紧凑 JSON 报文
    Serial.print("{\"type\":\"TELEMETRY\",\"seq\":");
    Serial.print(packetIndex);
    Serial.print(",\"node_id\":\"DT-NODE-01\"");
    Serial.print(",\"ax\":"); Serial.print(a.acceleration.x, 3);
    Serial.print(",\"ay\":"); Serial.print(a.acceleration.y, 3);
    Serial.print(",\"az\":"); Serial.print(a.acceleration.z, 3);
    Serial.print(",\"pitch\":"); Serial.print(pitch, 2);
    Serial.print(",\"roll\":"); Serial.print(roll, 2);
    Serial.print(",\"temp\":"); Serial.print(temp.temperature, 1);
    Serial.println("}");
  }
}
