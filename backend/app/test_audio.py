import sounddevice as sd
import soundfile as sf

samplerate = 44100
duration = 10

print(sd.query_devices())

device_id = 18 # Replace with your VB-CABLE device id

print("Recording started...")

audio = sd.rec(
    int(duration * samplerate),
    samplerate=samplerate,
    channels=2,
    device=device_id
)

sd.wait()

sf.write("test.wav", audio, samplerate)

print("Recording saved")