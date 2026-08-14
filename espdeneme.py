import serial
import time

# Raspberry Pi varsayılan USB seri portu
SERIAL_PORT = '/dev/ttyUSB0' 
BAUDRATE = 921600

try:
    # timeout=1 bağlantı koptuğunda kodun kilitlenmesini engeller
    ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=1)
    print(f"{SERIAL_PORT} portu dinleniyor")
except Exception as e:
    print(f"Hata: Seri port açılamadı! ESP'nin USB'den bağlı olduğundan emin ol.\nDetay: {e}")
    exit()

# Metrik değişkenleri
packet_count = 0
start_time = time.time()
last_packet_time = time.time()

expected_id = None
lost_packets = 0

print("-" * 50)
print("ESP-NOW PERFORMANS TESTİ BAŞLADI")
print("-" * 50)

try:
    while True:
        if ser.in_waiting > 0:
            try:
                # Ham veriyi metne çevir, hatalı byte gelirse yoksay (ignore)
                raw_data = ser.readline().decode('utf-8', errors='ignore').strip()
            except Exception:
                continue
            
            if not raw_data:
                continue

            current_time = time.time()
            packet_count += 1
            
            # 1. Jitter (Gecikme Dalgalanması) - İki paket arası süre
            delta_time_ms = (current_time - last_packet_time) * 1000 
            last_packet_time = current_time

            # 2. Paket Kaybı Kontrolü
            # ESP'den gelen verinin başında bir paket sırası (ID) olduğunu varsayıyoruz.
            # Örn: "154, 25.4, 60" -> İlk değer paket ID'si.
            try:
                parsed_values = raw_data.split(',')
                current_id = int(parsed_values[0])
                
                if expected_id is not None:
                    if current_id > expected_id:
                        lost = current_id - expected_id
                        lost_packets += lost
                        print(f"{lost} paket atlandı! (Gelen ID: {current_id})")
                
                expected_id = current_id + 1
            except (ValueError, IndexError):
                # Veride ID numarası yoksa çökmesini engelle, sadece hızı ölçmeye devam et
                pass 

            # 3. Saniyelik Özet Raporu
            elapsed_time = current_time - start_time
            if elapsed_time >= 1.0: 
                freq = packet_count / elapsed_time
                print(f"Hız: {freq:.1f} Hz | Son Aralık: {delta_time_ms:.1f} ms | Toplam Kayıp: {lost_packets}")
                
                # Sayacı ve zamanı sıfırla
                packet_count = 0
                start_time = time.time()

except KeyboardInterrupt:
    print("\nTest sonlandırıldı. ")
    ser.close()