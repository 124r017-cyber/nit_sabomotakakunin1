import time
import math
import sys

from pyftdi.i2c import I2cController

# --- サーボモーターの仕様に合わせた設定 ---
SERVO_FREQUENCY_HZ = 50
SERVO_MIN_PULSE_US = 500
SERVO_MAX_PULSE_US = 1833

# --- PCA9685制御クラス (変更なし) ---
class PCA9685:
    def __init__(self, i2c, address=0x40):
        self.i2c = i2c.get_port(address)
        self.reset()
    def reset(self):
        self.i2c.write_to(0x00, bytes([0x00])); time.sleep(0.01)
    def set_pwm_freq(self, freq_hz):
        prescale_val = 25000000.0 / 4096.0 / float(freq_hz) - 1.0
        prescale = int(math.floor(prescale_val + 0.5))
        old_mode = self.i2c.read_from(0x00, 1)[0]
        new_mode = (old_mode & 0x7F) | 0x10
        self.i2c.write_to(0x00, bytes([new_mode]))
        self.i2c.write_to(0xFE, bytes([prescale]))
        self.i2c.write_to(0x00, bytes([old_mode])); time.sleep(0.005)
        self.i2c.write_to(0x00, bytes([old_mode | 0xa0])); time.sleep(0.005)
    def set_pwm(self, channel, on, off):
        reg = 0x06 + 4 * channel
        self.i2c.write_to(reg, bytes([on & 0xFF, on >> 8, off & 0xFF, off >> 8]))

# --- サーボ角度を制御する関数 (変更なし) ---
def set_servo_angle(pca, channel, angle):
    pulse_us = SERVO_MIN_PULSE_US + (angle / 180.0) * (SERVO_MAX_PULSE_US - SERVO_MIN_PULSE_US)
    period_us = 1000000.0 / SERVO_FREQUENCY_HZ
    duty_cycle = int((pulse_us / period_us) * 4095)
    pca.set_pwm(channel, 0, duty_cycle)
    print(f"チャンネル {channel} を {angle} 度に設定しました。")

# --- 動作チェックを行うための関数 (変更なし) ---
def run_test_sequence(pca, channel):
    print(f"\n--- チャンネル {channel} の動作チェック開始 ---")
    time.sleep(1.5); set_servo_angle(pca, channel, 90)
    time.sleep(1.5); set_servo_angle(pca, channel, 180)
    time.sleep(1.5); set_servo_angle(pca, channel, 0)
    time.sleep(1.5); print(f"--- チャンネル {channel} のチェック完了 ---")

# --- メイン処理 ---
def main():
    pca = None
    servo_channel_1 = 0
    servo_channel_2 = 1
    
    try:
        print("FT232Hに接続しています...")
        i2c = I2cController()
        i2c.configure('ftdi://ftdi:232h/1')
        
        # ★★★ ここをお客様の基板に合わせて設定します ★★★
        # A0をハンダ付けした基板を使うため、アドレスを0x41に設定
        pca = PCA9685(i2c, address=0x41)
        print("PCA9685 (アドレス 0x41) の初期化完了。")
        
        pca.set_pwm_freq(SERVO_FREQUENCY_HZ)
        print(f"PWM周波数を {SERVO_FREQUENCY_HZ} Hzに設定しました。")
        
        print("\n両サーボを初期位置 (0度) に設定します...")
        set_servo_angle(pca, servo_channel_1, 0)
        set_servo_angle(pca, servo_channel_2, 0)
        time.sleep(1)

    except Exception as e:
        print(f"エラー: ハードウェアの初期化に失敗しました: {e}")
        sys.exit()

    try:
        run_test_sequence(pca, servo_channel_1)
        run_test_sequence(pca, servo_channel_2)
        print("\n全ての動作チェックが完了しました。")

    except KeyboardInterrupt:
        print("\nユーザーによりプログラムが中断されました。")
    finally:
        if pca:
            print("両方のサーボのPWM出力を停止します。")
            pca.set_pwm(servo_channel_1, 0, 0)
            pca.set_pwm(servo_channel_2, 0, 0)
        print("プログラムを終了します。")

if __name__ == '__main__':
    main()