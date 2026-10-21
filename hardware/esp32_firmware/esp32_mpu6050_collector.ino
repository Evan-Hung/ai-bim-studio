/*
 * ESP32 + MPU6050 结构微振动与倾角数据采集固件
 * 适用于：小型结构健康监测 (SHM) 数字孪生平台
 * 
 * 接线说明：
 * ESP32 3V3  <---> MPU6050 VCC
 * ESP32 GND  <---> MPU6050 GND
 * ESP32 D21  <---> MPU6050 SDA
 * ESP32 D22  <---> MPU6050 SCL
 */

#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>

Adafruit_MPU6050 mpu;

// 采样周期配置 (毫秒)
// 10ms = 100Hz 采样率 (与平台 100Hz 遥测流对齐)
// 20ms = 50Hz 采样率
const unsigned long SAMPLE_INTERVAL_MS = 10;
unsigned long lastSampleTime = 0;

void setup() {
  Serial.begin(115200);
  while (!Serial) {
    delay(10);
  }

  // 初始化 I2C 总线 (ESP32 默认引脚：SDA=21, SCL=22)
  Wire.begin(21, 22);

  if (!mpu.begin()) {
    Serial.println("{\"status\": \"error\", \"message\": \"MPU6050 sensor not found! Please check wiring.\"}");
    while (1) {
      delay(500);
    }
  }

  // 设置加速度计量程 (高灵敏度微震推荐 +-2G 或 +-4G)
  mpu.setAccelerometerRange(MPU6050_RANGE_2_G);

  // 设置陀螺仪量程
  mpu.setGyroRange(MPU6050_RANGE_250_DEG);

  // 设置数字低通滤波器 (DLPF)，滤除高频电机与电磁干扰
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);

  Serial.println("{\"status\": \"ready\", \"message\": \"ESP32 MPU6050 SHM Collector Initialized.\"}");
  delay(100);
}

void loop() {
  unsigned long currentTime = millis();
  if (currentTime - lastSampleTime >= SAMPLE_INTERVAL_MS) {
    lastSampleTime = currentTime;

    sensors_event_t a, g, temp;
    mpu.getEvent(&a, &g, &temp);

    // 格式化为 JSON 字符串输出至串口
    // ax, ay, az 单位: m/s^2 (如需转换为 g 可除以 9.80665)
    Serial.print("{\"ts\":");
    Serial.print(currentTime);
    Serial.print(",\"node_id\":\"NODE-01\"");
    Serial.print(",\"ax\":"); Serial.print(a.acceleration.x, 3);
    Serial.print(",\"ay\":"); Serial.print(a.acceleration.y, 3);
    Serial.print(",\"az\":"); Serial.print(a.acceleration.z, 3);
    Serial.print(",\"gx\":"); Serial.print(g.gyro.x, 3);
    Serial.print(",\"gy\":"); Serial.print(g.gyro.y, 3);
    Serial.print(",\"gz\":"); Serial.print(g.gyro.z, 3);
    Serial.print(",\"temp\":"); Serial.print(temp.temperature, 2);
    Serial.println("}");
  }
}
