import time
import json
import sys
import queue
import serial
import sounddevice as sd
from vosk import Model, KaldiRecognizer

# ---------- Configuración ----------
SERIAL_PORT_CANDIDATOS = ["/dev/ttyACM0", "/dev/ttyUSB0"]  # Posibles puertos USB
BAUDRATE = 9600
SAMPLE_RATE = 16000  # tasa recomendada por Vosk
GRAMATICA = '["uno", "dos", "tres", "apagar"]'

MAPEO_COMANDOS = {
    "uno": "uno",
    "dos": "dos",
    "tres": "tres",
    "apagar": "apagar"
}

def abrir_serial():
    for port in SERIAL_PORT_CANDIDATOS:
        try:
            ser = serial.Serial(port, BAUDRATE, timeout=1)
            time.sleep(2)
            print(f"[OK] Conectado a {port}")
            return ser
        except Exception:
            pass
    print("[ERROR] No pude abrir el puerto serie. Revisá el cable o el puerto.")
    sys.exit(1)

def normalizar(texto):
    t = texto.strip().lower()
    return MAPEO_COMANDOS.get(t, None)

def main():
    arduino = abrir_serial()

    print("[...] Cargando modelo Vosk (puede tardar unos segundos)...")
    model = Model("model")  # asegurate que la carpeta 'model' existe con vosk-es
    recognizer = KaldiRecognizer(model, SAMPLE_RATE, GRAMATICA)

    q = queue.Queue()

    def callback(indata, frames, time_info, status):
        if status:
            print(status, file=sys.stderr)
        q.put(bytes(indata))

    with sd.RawInputStream(samplerate=SAMPLE_RATE,
                           blocksize=8000,
                           dtype="int16",
                           channels=1,
                           callback=callback):
        print("Decí un comando: 'uno', 'dos', 'tres' o 'apagar'. Ctrl+C para salir.")
        while True:
            data = q.get()
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                texto = result.get("text", "").strip()
                if not texto:
                    continue
                print(f"[Reconocido] {texto}")
                cmd = normalizar(texto)
                if cmd:
                    arduino.write((cmd + "\n").encode("utf-8"))
                    print(f"[Enviado → Arduino] {cmd}")
                else:
                    print("[Aviso] Comando no válido. Usa: uno/dos/tres/apagar.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaliendo por teclado.")
    except Exception as e:
        print("[ERROR]", e)
        sys.exit(1)
