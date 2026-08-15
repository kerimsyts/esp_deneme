import serial
import time
import sys
import zlib # CRC32 hesaplamak için

# ================= AYARLAR =================
SERIAL_PORT = '/dev/ttyUSB0'  # Windows'ta 'COM5' yap
BAUDRATE = 921600
# ===========================================

try:
    ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=0)
    print(f" {SERIAL_PORT} portu açıldı.")
except Exception as e:
    print(f" Hata: {e}")
    sys.exit()

def calculate_crc32(data: str):
    #C++ kodundaki crc32ForLine ile uyumlu CRC32 hesabı
    # Zlib'in crc32'si, C++'taki (yansıtılmış 0xEDB88320) ile birebir aynıdır.
    # unsigned 32-bit sonuç döner.
    return zlib.crc32(data.encode('utf-8')) & 0xFFFFFFFF

packet_count = 0
start_time = time.time()
last_packet_time = time.time()
send_id = 1
last_send_time = time.time()
SEND_INTERVAL = 0.05 
serial_buffer = ""

print("-" * 50)
print("ESP HABERLEŞME TESTİ BAŞLADI")
print("-" * 50)

try:
    while True:
        current_time = time.time()

        # 1. GÖNDERME (CRC32 EKLENMİŞ PAKET)
        if (current_time - last_send_time) >= SEND_INTERVAL:
            # Örnek veri: "ID:1,DATA:XXXX..."
            payload = f"ID:{send_id},DATA:{'X'*100}" 
            
            # CRC32 hesapla (8 hane hex, küçük harf)
            crc = calculate_crc32(payload)
            full_packet = f"{payload}*{crc:08x}\n"
            
            ser.write(full_packet.encode('utf-8'))
            send_id += 1
            last_send_time = current_time

        # 2. DİNLEME
        if ser.in_waiting > 0:
            incoming = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            serial_buffer += incoming
            
            if '\n' in serial_buffer:
                lines = serial_buffer.split('\n')
                serial_buffer = lines[-1]
                for raw_data in lines[:-1]:
                    raw_data = raw_data.strip()
                    if not raw_data: continue
                    
                    # Veriyi işle (Basit bir sayaç)
                    packet_count += 1
                    # Gelen veriyi debug için yazdırabilirsin:
                    # print(f"DEBUG: {raw_data}")

        # 3. RAPOR
        if (current_time - start_time) >= 1.0:
            print(f"Hız: {packet_count} Hz | Kayıp: ?")
            packet_count = 0
            start_time = current_time

        time.sleep(0.001)

except KeyboardInterrupt:
    ser.close()