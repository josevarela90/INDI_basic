from kivy.uix.image import Image
from openai import OpenAI
import speech_recognition as sr
import random
import threading
import subprocess
from pathlib import Path
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.videoplayer import VideoPlayer
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.text import LabelBase
from kivy.core.audio import SoundLoader # <<-- SONIDO: Importamos SoundLoader
import os
import queue
import tempfile

# --- CONFIGURACIÓN ---
LabelBase.register(name="TextFont", fn_regular="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
with open("apikey.txt", "r") as f: api_key = f.read().strip()
client = OpenAI(api_key=api_key)
KIVY_COLORS = {
    "red": (0.9, 0.2, 0.2, 1), "green": (0.2, 0.8, 0.3, 1), "blue": (0.2, 0.6, 1, 1),
    "purple": (0.7, 0.3, 0.9, 1), "black": (0.1, 0.1, 0.1, 1), "white": (1, 1, 1, 1)
}
try:
    with open("prompt.txt", "r", encoding="utf-8") as f: system_prompt = f.read()
except FileNotFoundError: system_prompt = "Eres un asistente virtual llamado INDI."


# === CLASE PRINCIPAL DE LA APLICACIÓN ===
class INDIApp(App):
    mic_index = None

    def build(self):
        Window.size = (900, 700)
        Window.clearcolor = KIVY_COLORS['white']
        self.layout = BoxLayout(orientation="vertical", padding=10, spacing=10)

        self.proceso_audio = None
        self.historial = [{"role": "system", "content": system_prompt}]
        self.app_state = 'idle'
        self.stop_listening_func = None
        self.countdown_event = None
        self.current_speech_file = None

        # <<-- SONIDO: Cargar el sonido una vez al iniciar la app
        self.start_sound = SoundLoader.load('start_sound.mp3')
        if not self.start_sound:
            print("Advertencia: No se encontró 'start_sound.mp3'. El sonido de inicio no funcionará.")

        # --- Widgets ---
        self.estado_label = Label(text="Presiona el botón y háblame.", font_size=18, size_hint=(1, 0.1), font_name="TextFont", color=KIVY_COLORS['black'])
        self.layout.add_widget(self.estado_label)

        self.face_image = Image(source='1.png', size_hint=(1, 0.65))
        self.layout.add_widget(self.face_image)

        self.interacciones = BoxLayout(orientation="vertical", size_hint=(1, 0.15))
        self.layout.add_widget(self.interacciones)

        self.video_widget = None

        self.btn_hablar = Button(
            text="Hablar con INDI", font_size=20, size_hint=(1, 0.1), font_name="TextFont",
            background_color=KIVY_COLORS['blue'], color=KIVY_COLORS['white']
        )
        self.btn_hablar.bind(on_press=self.toggle_interaccion)
        self.layout.add_widget(self.btn_hablar)

        Window.bind(on_request_close=self.on_request_close)

        return self.layout

    def on_request_close(self, *args):
        self.detener_proceso_activo()
        if self.current_speech_file and os.path.exists(self.current_speech_file):
            try:
                os.remove(self.current_speech_file)
            except OSError as e:
                print(f"Error al eliminar archivo temporal al cerrar: {e}")
        return False

    def animate_speaking(self, dt):
        if self.app_state != 'speaking': return False
        frame_actual = random.choice(['2.png', '3.png'])
        self.face_image.source = frame_actual

    # --- LÓGICA DE INTERACCIÓN ---
    def toggle_interaccion(self, instance):
        if self.app_state != 'idle':
            self.detener_proceso_activo()
        else:
            self.app_state = 'listening'
            self.btn_hablar.text = "Detener"
            threading.Thread(target=self.interactuar, daemon=True).start()

    def interactuar(self):
        pregunta = self._ejecutar_escucha()

        if self.app_state != 'listening' or pregunta is None:
            return

        self.app_state = 'thinking'
        Clock.schedule_once(lambda dt: self.mostrar_interaccion("Tú", pregunta))

        def start_thinking_ui():
            self.actualizar_estado("Generando respuesta...", "purple")
            self.face_image.source = '5.png'
        Clock.schedule_once(lambda dt: start_thinking_ui())

        if self.manejar_comandos_especiales(pregunta):
            return
        threading.Thread(target=self.consultar_chatgpt_async, args=(pregunta,), daemon=True).start()

    def _ejecutar_escucha(self):
        audio_queue = queue.Queue()
        def audio_callback(r, audio):
            audio_queue.put(audio)

        recognizer = sr.Recognizer(); recognizer.energy_threshold = 400
        mic = sr.Microphone(device_index=self.mic_index)

        with mic as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)

        def start_listening_ui():
            if self.app_state != 'listening': return

            # <<-- SONIDO: Reproducir el sonido justo al cambiar la UI
            if self.start_sound:
                self.start_sound.play()

            self.face_image.source = '7.png'
            def cuenta_regresiva(segundos):
                if self.app_state != 'listening' or segundos < 0: return
                self.actualizar_estado(f"Escuchando... {segundos}", "blue")
                if segundos > 0: self.countdown_event = Clock.schedule_once(lambda dt: cuenta_regresiva(segundos - 1), 1)
            Clock.schedule_once(lambda dt: cuenta_regresiva(5))
        Clock.schedule_once(lambda dt: start_listening_ui())

        self.stop_listening_func = recognizer.listen_in_background(mic, audio_callback, phrase_time_limit=10)

        try:
            audio_data = audio_queue.get(timeout=10)
            if self.app_state != 'listening': return None
        except queue.Empty:
            if self.app_state == 'listening': Clock.schedule_once(lambda dt: self.actualizar_estado("No detecté voz", "red"))
            self.reset_estado()
            return None

        try:
            if self.app_state != 'listening': return None
            Clock.schedule_once(lambda dt: self.actualizar_estado("Procesando audio...", "blue"))
            texto_reconocido = recognizer.recognize_google(audio_data, language="es-ES")
            return texto_reconocido
        except Exception:
            if self.app_state == 'listening': Clock.schedule_once(lambda dt: self.actualizar_estado("No entendí la voz", "red"))
            self.reset_estado()
            return None
        finally:
            if self.stop_listening_func:
                self.stop_listening_func(wait_for_stop=False)
                self.stop_listening_func = None

    def manejar_comandos_especiales(self, pregunta):
        pregunta_lower = pregunta.lower()
        if "salir" in pregunta_lower or "adiós" in pregunta_lower:
            self.sintetizar_y_hablar("Adiós, hasta pronto."); Clock.schedule_once(lambda dt: App.get_running_app().stop(), 2)
            return True
        if "campus" in pregunta_lower:
            self.sintetizar_y_hablar("Claro, te muestro el video."); Clock.schedule_once(lambda dt: self.reproducir_video(), 2)
            return True
        if "detener video" in pregunta_lower:
            self.sintetizar_y_hablar("Cerrando el video."); Clock.schedule_once(lambda dt: self.detener_video(), 1.5)
            return True
        return False

    def consultar_chatgpt_async(self, pregunta):
        try:
            if self.app_state != 'thinking': return
            self.historial.append({"role": "user", "content": pregunta})
            respuesta = client.chat.completions.create(model="gpt-4o-mini", messages=self.historial)
            if self.app_state != 'thinking': return
            texto = respuesta.choices[0].message.content
            if len(self.historial) > 10: self.historial = [self.historial[0]] + self.historial[-9:]
            self.historial.append({"role": "assistant", "content": texto})
            if self.app_state == 'thinking': Clock.schedule_once(lambda dt: self.sintetizar_y_hablar(texto))
        except Exception as e:
            print(f"Error de API de OpenAI (Chat): {e}")
            if self.app_state == 'thinking': Clock.schedule_once(lambda dt: self.sintetizar_y_hablar("Lo siento, tengo problemas de conexión."))

    def sintetizar_y_hablar(self, texto):
        def start_synthesis_ui():
            if self.app_state != 'thinking': return
            self.mostrar_interaccion("INDI", texto)
            self.actualizar_estado("Sintetizando voz...", "green")
            self.face_image.source = '4.png'
        Clock.schedule_once(lambda dt: start_synthesis_ui())

        threading.Thread(target=self._sintetizar_audio_en_hilo, args=(texto,), daemon=True).start()

    def _sintetizar_audio_en_hilo(self, texto):
        try:
            if self.app_state != 'thinking': return

            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp_file:
                self.current_speech_file = tmp_file.name

            with client.audio.speech.with_streaming_response.create(model="tts-1", voice="alloy", input=texto) as response:
                response.stream_to_file(self.current_speech_file)

            if self.app_state != 'thinking': return
            Clock.schedule_once(lambda dt: self._reproducir_audio_sintetizado())
        except Exception as e:
            print(f"Error de API de OpenAI (TTS): {e}")
            if self.app_state == 'thinking':
                Clock.schedule_once(lambda dt: self.actualizar_estado("Error al generar voz", "red"))
                self.reset_estado()

    def _reproducir_audio_sintetizado(self):
        if self.app_state != 'thinking': return
        self.app_state = 'speaking'

        def start_speaking_ui():
            self.actualizar_estado("Hablando...", "green")
            Clock.schedule_interval(self.animate_speaking, 0.3)
        Clock.schedule_once(lambda dt: start_speaking_ui())

        threading.Thread(target=self.reproducir_audio, daemon=True).start()

    def reproducir_audio(self):
        path = self.current_speech_file
        try:
            if not path: return
            self.proceso_audio = subprocess.Popen(["mpg123", "-q", str(path)])
            self.proceso_audio.wait()
        finally:
            if self.app_state == 'speaking':
                Clock.schedule_once(self.reset_estado)

            if path and os.path.exists(path):
                try:
                    os.remove(path)
                    self.current_speech_file = None
                except OSError as e:
                    print(f"No se pudo eliminar el archivo temporal {path}: {e}")

    # --- FUNCIONES DE DETENCIÓN Y REINICIO ---
    def detener_proceso_activo(self):
        if self.proceso_audio and self.proceso_audio.poll() is None:
            self.proceso_audio.terminate()
        self.reset_estado()

    def reset_estado(self, *args):
        self.app_state = 'idle'

        if self.stop_listening_func:
            self.stop_listening_func(wait_for_stop=False)
            self.stop_listening_func = None

        if self.countdown_event:
            self.countdown_event.cancel()
            self.countdown_event = None

        Clock.unschedule(self.animate_speaking)
        self.proceso_audio = None
        self.face_image.source = '1.png'
        self.actualizar_estado("Presiona el botón y háblame.", "black")
        self.btn_hablar.text = "Hablar con INDI"

    # --- VIDEO (Sin cambios) ---
    def reproducir_video(self):
        video_path = "video.mp4"
        if not os.path.exists(video_path):
            self.mostrar_interaccion("Sistema", "No se encontró video.mp4.")
            return
        if self.face_image.parent:
            self.layout.remove_widget(self.face_image)
        if self.video_widget is None:
            self.video_widget = VideoPlayer(source=video_path, state='play', options={'eos': 'loop'}, size_hint=(1, 0.65))
            self.video_widget.bind(state=self.on_video_state)
        self.layout.add_widget(self.video_widget, index=2)
        self.video_widget.state = 'play'
        self.mostrar_interaccion("INDI", "Reproduciendo video...")

    def detener_video(self, *args):
        if self.video_widget and self.video_widget.parent:
            self.video_widget.state = 'stop'
            self.layout.remove_widget(self.video_widget)
            self.layout.add_widget(self.face_image, index=2)
            self.mostrar_interaccion("INDI", "Video cerrado.")

    def on_video_state(self, instance, value):
        if value == "stop":
            Clock.schedule_once(self.detener_video)

    # --- HELPERS DE UI (Sin cambios) ---
    def actualizar_estado(self, texto, color="black"):
        self.estado_label.text = texto
        self.estado_label.color = KIVY_COLORS.get(color, KIVY_COLORS["black"])

    def mostrar_interaccion(self, origen, texto):
        if origen == "Tú": self.interacciones.clear_widgets()
        mensaje = Label(
            text=f"[b]{origen}:[/b] {texto}", markup=True, font_size=16,
            font_name="TextFont", halign="left", valign="top",
            color=KIVY_COLORS['black']
        )
        mensaje.bind(size=mensaje.setter("text_size"))
        self.interacciones.add_widget(mensaje, index=0)


# --- PUNTO DE ENTRADA ---
if __name__ == "__main__":
    print("-------------------------------------------")
    print("🎤 Micrófonos disponibles:")
    try:
        for index, name in enumerate(sr.Microphone.list_microphone_names()):
            print(f"   [{index}] {name}")
    except Exception as e:
        print(f"No se pudieron listar los micrófonos: {e}")
    print("-------------------------------------------")

    MIC_INDEX = 5

    app = INDIApp()
    app.mic_index = MIC_INDEX
    app.run()