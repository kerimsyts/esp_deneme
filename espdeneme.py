import serial
import time
import sys

# =========================================================
# AYARLAR (Çalıştırdığın cihaza göre burayı düzenle)
# =========================================================
# Raspberry Pi için: '/dev/ttyUSB0' veya '/dev/ttyUSB1'
# Windows Bilgisayar için: 'COM3', 'COM4' vb.
SERIAL_PORT = '/dev/ttyUSB0' 
BAUDRATE = 921600
# =========================================================

try:
    ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=1)
    print(f"{SERIAL_PORT} portu başarıyla açıldı.")
except Exception as e:
    print(f"Hata: Seri port açılamadı! Port adını kontrol et.\nDetay: {e}")
    sys.exit()

# --- DİNLEME (ALICI) DEĞİŞKENLERİ ---
packet_count = 0
start_time = time.time()
last_packet_time = time.time()
expected_id = None
lost_packets = 0

# --- GÖNDERME (VERİCİ) DEĞİŞKENLERİ ---
send_id = 1
last_send_time = time.time()
SEND_INTERVAL = 0.05  # Saniyede 20 paket gönderme (50ms bekleme)

print("-" * 50)
print("ESP-NOW TESTİ BAŞLADI")
print("-" * 50)

try:
    while True:
        current_time = time.time()

        # ---------------------------------------------------------
        # 1. GÖNDERME İŞLEMİ (220 Byte Dolgulu Paket)
        # ---------------------------------------------------------
        if (current_time - last_send_time) >= SEND_INTERVAL:
            # Temel veri + Paketi şişirmek için 200 adet 'X' karakteri
            base_data = f"{send_id}, 25.5, 90, "
            padding = "X" * 200 
            test_message = base_data + padding + "\n"
            
            ser.write(test_message.encode('utf-8'))
            
            send_id += 1
            last_send_time = current_time

        # ---------------------------------------------------------
        # 2. DİNLEME VE ANALİZ İŞLEMİ
        # ---------------------------------------------------------
        if ser.in_waiting > 0:
            try:
                # Gelen satırı oku ve temizle
                raw_data = ser.readline().decode('utf-8', errors='ignore').strip()
            except Exception:
                continue
            
            if not raw_data:
                continue

            packet_count += 1
            
            # Gecikme (Jitter) Hesaplama
            delta_time_ms = (current_time - last_packet_time) * 1000 
            last_packet_time = current_time

            # Paket Kayıp Hesaplama (ID Kontrolü)
            try:
                parsed_values = raw_data.split(',')
                current_id = int(parsed_values[0])
                
                if expected_id is not None:
                    if current_id > expected_id:
                        lost = current_id - expected_id
                        lost_packets += lost
                        print(f"[UYARI] {lost} paket atlandı! (Beklenen: {expected_id}, Gelen: {current_id})")
                
                expected_id = current_id + 1
            except (ValueError, IndexError):
                pass 

            # Saniyelik Rapor Ekrana Basma
            elapsed_time = current_time - start_time
            if elapsed_time >= 1.0: 
                freq = packet_count / elapsed_time
                print(f"Alınan Hız: {freq:.1f} Hz | Son Aralık (Jitter): {delta_time_ms:.1f} ms | Toplam Kayıp: {lost_packets}")
                
                # Sayacı sıfırla, yeni saniyeye geç
                packet_count = 0
                start_time = time.time()

except KeyboardInterrupt:
    print("\nTest sonlandırıldı.")
    ser.close()