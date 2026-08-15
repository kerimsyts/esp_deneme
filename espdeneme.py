import serial
import time
import sys

SERIAL_PORT = '/dev/ttyUSB0' 
BAUDRATE = 921600  

try:
    # timeout=0 YAPILDI! Artık veri yoksa kod 1 saniye donup beklemeyecek.
    ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=0)
    print(f" {SERIAL_PORT} portu dinleniyor")
except Exception as e:
    print(f" Hata: Seri port açılamadı!\nDetay: {e}")
    sys.exit()

# --- METRİKLER ---
packet_count = 0
start_time = time.time()
last_packet_time = time.time()
expected_id = None
lost_packets = 0

send_id = 1
last_send_time = time.time()
SEND_INTERVAL = 0.05  # 50 ms'de bir atış yapacak

# YENİ: Gelen veriyi bekletmeden depolayacağımız havuz (Buffer)
serial_buffer = "" 

print("-" * 50)
print("ESP-NOW PERFORMANS TESTİ BAŞLADI")
print("-" * 50)

try:
    while True:
        current_time = time.time()

        # ---------------------------------------------------------
        # 1. GÖNDERME İŞLEMİ
        # ---------------------------------------------------------
        if (current_time - last_send_time) >= SEND_INTERVAL:
            base_data = f"{send_id}, 25.5, 90, "
            padding = "X" * 200 
            test_message = base_data + padding + "\n"
            
            ser.write(test_message.encode('utf-8'))
            send_id += 1
            last_send_time = current_time

        # ---------------------------------------------------------
        # 2. DİNLEME VE ANALİZ (BLOKLANMAYAN YÖNTEM)
        # ---------------------------------------------------------
        if ser.in_waiting > 0:
            # USB'de bekleyen ne varsa beklemeden, saniyesinde çek ve havuza at
            incoming_bytes = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            serial_buffer += incoming_bytes
            
            # Eğer havuzda tamamlanmış bir satır (Enter karakteri) biriktiyse:
            if '\n' in serial_buffer:
                # Veriyi satırlara böl
                lines = serial_buffer.split('\n')
                
                # Son satır büyük ihtimalle yarım gelmiştir, onu bir sonraki döngüye sakla
                serial_buffer = lines[-1] 
                
                # Tamamlanmış tüm satırları sırayla işle
                for raw_data in lines[:-1]:
                    raw_data = raw_data.strip()
                    if not raw_data: continue 
                    print(f"DEBUG: Gelen veri: {raw_data}")    

                    packet_count += 1
                    current_packet_time = time.time()
                    delta_time_ms = (current_packet_time - last_packet_time) * 1000 
                    last_packet_time = current_packet_time

                    try:
                        parsed_values = raw_data.split(',')
                        current_id = int(parsed_values[0])
                        
                        if expected_id is not None:
                            if current_id > expected_id:
                                lost = current_id - expected_id
                                lost_packets += lost
                                print(f" {lost} paket atlandı! (Gelen ID: {current_id})")
                        expected_id = current_id + 1
                    except (ValueError, IndexError):
                        pass 

        # ---------------------------------------------------------
        # 3. KESİNTİSİZ SANİYELİK RAPOR
        # ---------------------------------------------------------
        elapsed_time = current_time - start_time
        if elapsed_time >= 1.0: 
            freq = packet_count / elapsed_time
            # Jitter hesaplanırken hata vermemesi için son değeri kontrol edelim
            try:
                jitter = delta_time_ms
            except NameError:
                jitter = 0.0

            print(f"Hız: {freq:.1f} Hz | Son Aralık: {jitter:.1f} ms | Toplam Kayıp: {lost_packets}")
            
            packet_count = 0
            start_time = current_time

        # İşlemcinin (CPU) %100'e vurup USB hattını kilitlesini engellemek için 1 milisaniyelik nefes payı
        time.sleep(0.001)

except KeyboardInterrupt:
    print("\n Test sonlandırıldı.")
    ser.close()