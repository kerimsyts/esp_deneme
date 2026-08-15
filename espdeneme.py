import serial
import time
import sys
import zlib

# ================= AYARLAR =================
# Windows için: 'COM5' | Raspberry Pi için: '/dev/ttyUSB0'
SERIAL_PORT = '/dev/ttyUSB0' 
BAUDRATE = 921600
# ===========================================

try:
    ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=0)
    print(f" {SERIAL_PORT} portu açıldı. Performans analizi başlıyor")
except Exception as e:
    print(f" Hata: {e}")
    sys.exit()

# --- METRİKLER ---
packet_count = 0
lost_packets = 0
last_id = -1
expected_id = 0
start_time = time.time()
last_packet_time = time.time()
send_id = 1
last_send_time = time.time()
SEND_INTERVAL = 0.05 # 20 Hz
serial_buffer = ""

def calculate_crc32(data: str):
    return zlib.crc32(data.encode('utf-8')) & 0xFFFFFFFF

print("-" * 50)
print("ESP TESTİ BAŞLADI")
print("-" * 50)

try:
    while True:
        current_time = time.time()

        # 1. GÖNDERME (CRC32 UYUMLU PAKET)
        if (current_time - last_send_time) >= SEND_INTERVAL:
            # Protokol: "ID:x,DATA:..."
            payload = f"ID:{send_id},DATA:{'X'*100}" 
            crc = calculate_crc32(payload)
            full_packet = f"{payload}*{crc:08x}\n"
            ser.write(full_packet.encode('utf-8'))
            send_id += 1
            last_send_time = current_time

        # 2. DİNLEME VE ANALİZ
        if ser.in_waiting > 0:
            incoming = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            serial_buffer += incoming
            
            if '\n' in serial_buffer:
                lines = serial_buffer.split('\n')
                serial_buffer = lines[-1]
                for raw_data in lines[:-1]:
                    raw_data = raw_data.strip()
                    if not raw_data or '*' not in raw_data: continue
                    
                    # CRC kısmını ayır, sadece ID'li kısma odaklan
                    data_part = raw_data.split('*')[0]
                    
                    # ID'yi parse et (Örn: "ID:1,DATA:...")
                    try:
                        if "ID:" in data_part:
                            current_id = int(data_part.split(',')[0].split(':')[1])
                            
                            # Jitter (Gecikme) Hesapla
                            jitter = (current_time - last_packet_time) * 1000
                            last_packet_time = current_time
                            
                            # Paket Kaybı Hesapla
                            if last_id != -1 and current_id > (last_id + 1):
                                lost = current_id - (last_id + 1)
                                lost_packets += lost
                                print(f" KAYIP: {lost} paket atlandı! (Gelen: {current_id})")
                            
                            last_id = current_id
                            packet_count += 1
                    except:
                        continue

        # 3. RAPORLAMA (Her saniye)
        if (current_time - start_time) >= 1.0:
            elapsed = current_time - start_time
            freq = packet_count / elapsed
            # Jitter hesapla (ms)
            jitter_val = (current_time - last_packet_time) * 1000
            
            print(f"Hız: {freq:.1f} Hz | Jitter: {jitter_val:.1f} ms | Kayıp: {lost_packets}")
            
            packet_count = 0
            start_time = current_time

        time.sleep(0.001)

except KeyboardInterrupt:
    ser.close()