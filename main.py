import webbrowser
import threading
import time
import random
from datetime import datetime
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivymd.app import MDApp
from kivy.lang import Builder
from kivy.core.window import Window
from kivymd.uix.screen import MDScreen
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivy.properties import StringProperty
from kivy.animation import Animation
from kivy.config import Config
from google import genai
from google.genai import types
from kivy.core.text import LabelBase
import database as db

LabelBase.register(
    name="Roboto",
    fn_regular="C:/Windows/Fonts/seguiemj.ttf",
    fn_bold="C:/Windows/Fonts/seguiemj.ttf"
)

API_KEY_GEMINI = ""
Config.set('input', 'mouse', 'mouse,multitouch_on_demand')
Window.size = (360, 640)
Window.softinput_mode = "below_target"

API_KEY_OPENAI = ""


# =============================================================
# GESTOR DE SESIÓN Y PROGRESO DEL USUARIO
# =============================================================
class UsuarioActual:
    def __init__(self):
        self.id = None
        self.nombre = "Usuario"
        self.correo = "usuario@correo.com"


class ControladorProgreso:
    def __init__(self):
        self.racha_dias = 1
        self.ultima_fecha = datetime.now().date()
        self.segundos_ejercicios = 0
        self.segundos_chat = 0
        self.ejercicios_completados = 0

    def cargar_desde_db(self, usuario_id):
        datos = db.obtener_progreso(usuario_id)
        if datos:
            self.racha_dias = datos["racha_dias"]
            self.ultima_fecha = datos["ultima_fecha"] or datetime.now().date()
            self.segundos_ejercicios = datos["segundos_ejercicios"]
            self.segundos_chat = datos["segundos_chat"]
            self.ejercicios_completados = datos["ejercicios_completados"]

    def guardar_en_db(self):
        if USUARIO.id:
            db.actualizar_progreso(
                USUARIO.id, self.racha_dias, self.ultima_fecha,
                self.segundos_ejercicios, self.segundos_chat, self.ejercicios_completados
            )

    def registrar_actividad_diaria(self):
        hoy = datetime.now().date()
        diferencia = (hoy - self.ultima_fecha).days
        if diferencia == 1:
            self.racha_dias += 1
            self.ultima_fecha = hoy
        elif diferencia > 1:
            self.racha_dias = 1
            self.ultima_fecha = hoy
        self.guardar_en_db()

    def sumar_tiempo_ejercicio(self, segundos):
        self.segundos_ejercicios += segundos
        self.registrar_actividad_diaria()

    def sumar_tiempo_chat(self, segundos):
        self.segundos_chat += segundos
        self.registrar_actividad_diaria()

    def get_minutos_totales(self):
        totales = self.segundos_ejercicios + self.segundos_chat
        return round(totales / 60, 1)


USUARIO = UsuarioActual()
PROGRESO = ControladorProgreso()


class ControladorRecuperacion:
    def __init__(self):
        self.fecha_inicio = None
        self.dinero_diario = 150.0
        self.sustancia = "Sustancia"

    def cargar_desde_db(self, usuario_id):
        datos = db.obtener_recuperacion(usuario_id)
        if datos:
            self.fecha_inicio = datos["fecha_inicio"]
            self.dinero_diario = float(datos["dinero_diario"])
        else:
            self.fecha_inicio = None

    def iniciar_sobriedad(self, gasto_diario=150.0):
        self.fecha_inicio = datetime.now()
        self.dinero_diario = gasto_diario
        if USUARIO.id:
            db.guardar_recuperacion(USUARIO.id, self.fecha_inicio, self.dinero_diario)

    def reiniciar_contador(self):
        self.fecha_inicio = datetime.now()
        if USUARIO.id:
            db.guardar_recuperacion(USUARIO.id, self.fecha_inicio, self.dinero_diario)


RECUPERACION = ControladorRecuperacion()


# =============================================================
# CLASE BASE Y PANTALLAS
# =============================================================
class BaseScreen(MDScreen):
    def ir_a_pantalla(self, nombre_pantalla):
        Clock.schedule_once(lambda dt: self._cambiar(nombre_pantalla), 0.1)

    def _cambiar(self, nombre_pantalla):
        self.manager.current = nombre_pantalla


class LoginScreen(BaseScreen):
    def mostrar_alerta(self, titulo, texto):
        dialogo = MDDialog(
            title=titulo,
            text=texto,
            buttons=[MDRaisedButton(text="OK", on_release=lambda x: dialogo.dismiss())]
        )
        dialogo.open()

    def iniciar_sesion(self, correo, password):
        correo = correo.strip()
        password = password.strip()
        if not correo or not password:
            self.mostrar_alerta("Campos vacíos", "Por favor ingresa tu correo y contraseña.")
            return

        usuario = db.verificar_login(correo, password)
        if usuario:
            USUARIO.id = usuario["id"]
            USUARIO.nombre = usuario["nombre"]
            USUARIO.correo = usuario["correo"]
            PROGRESO.cargar_desde_db(USUARIO.id)
            RECUPERACION.cargar_desde_db(USUARIO.id)
            self.ir_a_pantalla('home')
        else:
            self.mostrar_alerta("Error de acceso", "Correo o contraseña incorrectos.")


class RegisterScreen(BaseScreen):
    def ir_a_login(self):
        self.ir_a_pantalla('login')

    def mostrar_alerta(self, titulo, texto):
        dialogo = MDDialog(
            title=titulo,
            text=texto,
            buttons=[MDRaisedButton(text="OK", on_release=lambda x: dialogo.dismiss())]
        )
        dialogo.open()

    def registrar_cuenta(self, nombre, correo, password):
        nombre = nombre.strip()
        correo = correo.strip()
        password = password.strip()

        if not nombre or not correo or not password:
            self.mostrar_alerta("Campos vacíos", "Completa todos los campos para registrarte.")
            return

        nuevo_id = db.registrar_usuario(nombre, correo, password)
        if nuevo_id:
            USUARIO.id = nuevo_id
            USUARIO.nombre = nombre.split()[0][:12]
            USUARIO.correo = correo
            PROGRESO.cargar_desde_db(USUARIO.id)
            RECUPERACION.cargar_desde_db(USUARIO.id)
            self.ir_a_pantalla('home')
        else:
            self.mostrar_alerta("Error", "No se pudo crear la cuenta. Es posible que el correo ya esté registrado.")


class HomeScreen(BaseScreen):
    nombre_usuario = StringProperty("Usuario")

    def on_enter(self):
        self.nombre_usuario = USUARIO.nombre
        self.ids.lbl_racha_home.text = f"🔥 {PROGRESO.racha_dias} Días de Racha"

    def activar_boton_panico(self):
        dialogo = MDDialog(
            title="🚨 Asistencia de Emergencia",
            text="Si sientes que estás en peligro o necesitas hablar con un especialista de inmediato, podemos conectarte con una línea de ayuda gratuita 24/7.",
            buttons=[
                MDFlatButton(
                    text="CANCELAR",
                    on_release=lambda x: dialogo.dismiss()
                ),
                MDRaisedButton(
                    text="LLAMAR AHORA",
                    md_bg_color=(0.8, 0.2, 0.2, 1),
                    on_release=lambda x: self._llamar_linea_crisis(dialogo)
                ),
            ],
        )
        dialogo.open()

    def _llamar_linea_crisis(self, dialogo):
        dialogo.dismiss()
        webbrowser.open("tel:8009112000")


class MoodRegisterScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.estado_seleccionado = None

    def seleccionar_estado(self, estado):
        self.estado_seleccionado = estado
        if 'lbl_estado_seleccionado' in self.ids:
            self.ids.lbl_estado_seleccionado.text = f"Estado seleccionado: {estado}"

    def guardar_animo(self):
        if not self.estado_seleccionado:
            dialogo = MDDialog(
                title="Selecciona un estado",
                text="Por favor elige cómo te sientes antes de guardar.",
                buttons=[MDRaisedButton(text="OK", on_release=lambda x: dialogo.dismiss())]
            )
            dialogo.open()
            return

        nota = ""
        if 'input_nota_animo' in self.ids:
            nota = self.ids.input_nota_animo.text.strip()

        exito = False
        if USUARIO.id:
            exito = db.guardar_estado_animo(USUARIO.id, self.estado_seleccionado, nota)

        if exito:
            PROGRESO.registrar_actividad_diaria()
            self.estado_seleccionado = None
            if 'input_nota_animo' in self.ids:
                self.ids.input_nota_animo.text = ""
            if 'lbl_estado_seleccionado' in self.ids:
                self.ids.lbl_estado_seleccionado.text = "Selecciona cómo te sientes hoy"

            dialogo = MDDialog(
                title="¡Registro guardado!",
                text="Tu estado de ánimo se ha guardado correctamente.",
                buttons=[MDRaisedButton(text="ACEPTAR", on_release=lambda x: self._cerrar_y_volver(dialogo))]
            )
            dialogo.open()
        else:
            dialogo = MDDialog(
                title="Error",
                text="No se pudo guardar el registro en la base de datos.",
                buttons=[MDRaisedButton(text="OK", on_release=lambda x: dialogo.dismiss())]
            )
            dialogo.open()

    def _cerrar_y_volver(self, dialogo):
        dialogo.dismiss()
        self.ir_a_pantalla('home')


class ExercisesScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sonido_actual = None

    def reproducir_sonido(self, ruta_archivo, nombre):
        if self.sonido_actual:
            self.sonido_actual.stop()

        self.sonido_actual = SoundLoader.load(ruta_archivo)
        if self.sonido_actual:
            self.sonido_actual.loop = True
            self.sonido_actual.play()
            self.ids.lbl_sonido_actual.text = f"🎵 Reproduciendo: {nombre}"
        else:
            self.ids.lbl_sonido_actual.text = f"⚠️ No se encontró: {ruta_archivo}"

    def detener_sonido(self):
        if self.sonido_actual:
            self.sonido_actual.stop()
            self.sonido_actual = None
        self.ids.lbl_sonido_actual.text = "🔇 Audio detenido"

    def on_leave(self):
        self.detener_sonido()


class ExerciseDetailScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.activo = False
        self.fase = 0
        self.contador = 0
        self.segundos_sesion = 0
        self.evento_clock = None

    def iniciar_ejercicio(self):
        if not self.activo:
            self.activo = True
            self.ids.btn_inicio.text = "PAUSAR Y GUARDAR"
            self.fase = 0
            self.segundos_sesion = 0
            self._siguiente_fase()
            self.evento_clock = Clock.schedule_interval(self._actualizar_tiempo, 1)
        else:
            self.detener_ejercicio()

    def _siguiente_fase(self):
        if self.fase == 0:
            self.ids.lbl_instruccion.text = "🫁 Inhala lentamente..."
            self.contador = 4
        elif self.fase == 1:
            self.ids.lbl_instruccion.text = "🛑 Mantén el aire..."
            self.contador = 7
        elif self.fase == 2:
            self.ids.lbl_instruccion.text = "🌬️ Exhala suavemente..."
            self.contador = 8

        self.ids.lbl_contador.text = str(self.contador)

    def _actualizar_tiempo(self, dt):
        self.segundos_sesion += 1
        self.contador -= 1
        if self.contador > 0:
            self.ids.lbl_contador.text = str(self.contador)
        else:
            self.fase = (self.fase + 1) % 3
            self._siguiente_fase()

    def detener_ejercicio(self):
        if self.activo:
            self.activo = False
            if self.evento_clock:
                self.evento_clock.cancel()
            if self.segundos_sesion > 0:
                PROGRESO.ejercicios_completados += 1
                PROGRESO.sumar_tiempo_ejercicio(self.segundos_sesion)
            self.ids.btn_inicio.text = "COMENZAR"
            self.ids.lbl_instruccion.text = "¡Excelente trabajo! Tiempo guardado."
            self.ids.lbl_contador.text = "4-7-8"

    def regresar(self):
        self.detener_ejercicio()
        self.ir_a_pantalla('exercises')


class GroundingScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.paso_actual = 0
        self.pasos = [
            ("Observa 5 cosas a tu alrededor", "Mencionas 5 objetos visuales que veas ahora."),
            ("Toca 4 texturas u objetos", "Siente la textura de tu ropa, la mesa, etc."),
            ("Escucha 3 sonidos cercanos", "Presta atención al ambiente y distingue 3 ruidos."),
            ("Percibe 2 olores distintos", "Inhala profundo e identifica 2 aromas."),
            ("Identifica 1 sabor", "Nota el sabor en tu boca o toma un sorbo de agua.")
        ]

    def on_enter(self):
        self.paso_actual = 0
        self._actualizar_vista()

    def siguiente_paso(self):
        if self.paso_actual < len(self.pasos) - 1:
            self.paso_actual += 1
            self._actualizar_vista()
        else:
            PROGRESO.ejercicios_completados += 1
            PROGRESO.sumar_tiempo_ejercicio(120)
            dialogo = MDDialog(
                title="¡Ejercicio Completado!",
                text="Has completado la técnica de Anclaje. Estás presente y a salvo aquí y ahora.",
                buttons=[MDRaisedButton(text="ACEPTAR", on_release=lambda x: self._cerrar_dialogo(dialogo))]
            )
            dialogo.open()

    def _cerrar_dialogo(self, dialogo):
        dialogo.dismiss()
        self.ir_a_pantalla('exercises')

    def _actualizar_vista(self):
        titulo, desc = self.pasos[self.paso_actual]
        self.ids.lbl_paso_titulo.text = titulo
        self.ids.lbl_paso_desc.text = desc
        self.ids.lbl_paso_num.text = f"Paso {self.paso_actual + 1} de 5"


class MuscularScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.activo = False
        self.fase_grupo = 0
        self.contador = 0
        self.es_tension = True
        self.segundos_sesion = 0
        self.evento_clock = None
        self.grupos = [
            "Hombros y Cuello (Sube los hombros hacia las orejas)",
            "Manos y Brazos (Cierra los puños con fuerza)",
            "Rostro (Frunce el ceño y aprieta los labios)",
            "Piernas y Pies (Tensa los muslos y estira las puntas)"
        ]

    def iniciar_ejercicio(self):
        if not self.activo:
            self.activo = True
            self.ids.btn_inicio_muscular.text = "PAUSAR Y GUARDAR"
            self.fase_grupo = 0
            self.es_tension = True
            self.segundos_sesion = 0
            self._siguiente_fase()
            self.evento_clock = Clock.schedule_interval(self._actualizar_tiempo, 1)
        else:
            self.detener_ejercicio()

    def _siguiente_fase(self):
        grupo = self.grupos[self.fase_grupo]
        if self.es_tension:
            self.ids.lbl_instruccion_muscular.text = f"💪 TENSA 5 SEG:\n{grupo}"
            self.contador = 5
        else:
            self.ids.lbl_instruccion_muscular.text = f"🧘 SOLTAR Y RELAJAR 10 SEG:\nSiente la ligereza..."
            self.contador = 10

        self.ids.lbl_contador_muscular.text = str(self.contador)

    def _actualizar_tiempo(self, dt):
        self.segundos_sesion += 1
        self.contador -= 1
        if self.contador > 0:
            self.ids.lbl_contador_muscular.text = str(self.contador)
        else:
            if self.es_tension:
                self.es_tension = False
            else:
                self.es_tension = True
                self.fase_grupo = (self.fase_grupo + 1) % len(self.grupos)
            self._siguiente_fase()

    def detener_ejercicio(self):
        if self.activo:
            self.activo = False
            if self.evento_clock:
                self.evento_clock.cancel()
            if self.segundos_sesion > 0:
                PROGRESO.ejercicios_completados += 1
                PROGRESO.sumar_tiempo_ejercicio(self.segundos_sesion)
            self.ids.btn_inicio_muscular.text = "COMENZAR"
            self.ids.lbl_instruccion_muscular.text = "Presiona Comenzar para guiar la relajación"
            self.ids.lbl_contador_muscular.text = "Relajación"

    def regresar(self):
        self.detener_ejercicio()
        self.ir_a_pantalla('exercises')


class ActivitiesScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.afirmaciones = [
            "✨ Mis emociones son válidas y está bien sentirme así.",
            "🌿 Este momento pasará y volveré a sentir tranquilidad.",
            "💪 Soy más fuerte que los pensamientos de ansiedad.",
            "❤️ Estoy haciendo lo mejor que puedo y eso es suficiente.",
            "🛡️ Tengo el control de mi respiración y de mi presente."
        ]
        self.burbujas_explotadas = 0

    def soltar_preocupacion(self):
        texto = self.ids.input_preocupacion.text.strip()
        if texto:
            card = self.ids.globo_card
            anim = Animation(y=card.y + 120, opacity=0, d=1.2)

            def _reset_globo(*args):
                card.y -= 120
                card.opacity = 1
                self.ids.input_preocupacion.text = ""
                PROGRESO.sumar_tiempo_ejercicio(30)
                dialogo = MDDialog(
                    title="🎈 ¡Pensamiento Liberado!",
                    text="Has soltado esta preocupación. Recuerda que no todo lo que piensas te define.",
                    buttons=[MDRaisedButton(text="GRACIAS", on_release=lambda x: dialogo.dismiss())]
                )
                dialogo.open()

            anim.bind(on_complete=_reset_globo)
            anim.start(card)

    def siguiente_afirmacion(self):
        nueva_afirmacion = random.choice(self.afirmaciones)
        while nueva_afirmacion == self.ids.lbl_afirmacion.text:
            nueva_afirmacion = random.choice(self.afirmaciones)

        self.ids.lbl_afirmacion.text = nueva_afirmacion
        PROGRESO.sumar_tiempo_ejercicio(15)

    def explotar_burbuja(self, btn, emoji):
        if btn.disabled:
            return

        btn.disabled = True
        btn.text = f"✨ {emoji}"
        btn.md_bg_color = (0.3, 0.8, 0.4, 1)
        self.burbujas_explotadas += 1
        self.ids.lbl_burbujas_status.text = f"🫧 Burbujas liberadas: {self.burbujas_explotadas}"
        PROGRESO.sumar_tiempo_ejercicio(10)

        Clock.schedule_once(lambda dt: self.restaurar_burbuja(btn), 10)

    def restaurar_burbuja(self, btn):
        palabras_negativas = ["💭 Estrés", "💭 Miedo", "💭 Dudas", "💭 Ansiedad", "💭 Enojo"]
        btn.text = random.choice(palabras_negativas)
        btn.md_bg_color = (0.5, 0.2, 0.8, 1)
        btn.disabled = False

    def guardar_gratitud(self):
        texto = self.ids.input_gratitud.text.strip()
        if texto:
            if USUARIO.id:
                db.guardar_gratitud(USUARIO.id, texto)
            self.ids.input_gratitud.text = ""
            PROGRESO.ejercicios_completados += 1
            PROGRESO.sumar_tiempo_ejercicio(60)
            dialogo = MDDialog(
                title="📓 Gratitud Guardada",
                text="Reconocer las cosas buenas alimenta tu bienestar emocional.",
                buttons=[MDRaisedButton(text="ACEPTAR", on_release=lambda x: dialogo.dismiss())]
            )
            dialogo.open()


# =============================================================
# PANTALLA DE CHAT (CON CARGA DE HISTORIAL DESDE MYSQL) 💬
# =============================================================
class ChatScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.segundos_chat_sesion = 0
        self.evento_timer_chat = None
        self.historial_conversacion = []

    def on_enter(self):
        self.segundos_chat_sesion = 0
        self.evento_timer_chat = Clock.schedule_interval(self._cronometro_chat, 1)
        self.cargar_historial()

    def cargar_historial(self):
        if not USUARIO.id:
            return

        self.ids.chat_container.clear_widgets()
        self.historial_conversacion.clear()
        mensajes = db.obtener_historial_chat(USUARIO.id)

        if not mensajes:
            self.agregar_burbuja_chat("Hola, soy Hanni. ¿Cómo te sientes hoy?", es_usuario=False)
            return

        for msg in mensajes:
            es_usuario = (msg['remitente'] == 'usuario')
            texto = msg['mensaje']
            self.agregar_burbuja_chat(texto, es_usuario=es_usuario)

            if es_usuario:
                self.historial_conversacion.append(f"Usuario ({USUARIO.nombre}): {texto}")
            else:
                self.historial_conversacion.append(f"Hanni: {texto}")

    def _cronometro_chat(self, dt):
        self.segundos_chat_sesion += 1

    def on_leave(self):
        if self.evento_timer_chat:
            self.evento_timer_chat.cancel()
        if self.segundos_chat_sesion > 0:
            PROGRESO.sumar_tiempo_chat(self.segundos_chat_sesion)

    def enviar_mensaje(self):
        texto = self.ids.input_mensaje.text.strip()
        if not texto:
            return

        self.agregar_burbuja_chat(texto, es_usuario=True)
        self.ids.input_mensaje.text = ""

        threading.Thread(target=self._procesar_respuesta_ia, args=(texto,), daemon=True).start()

    def _construir_personalidad_ia(self):
        """Define la personalidad empática e inyecta los datos reales del usuario."""
        return (
            f"Eres Hanni, una acompañante de bienestar emocional cálida, empática, humana y comprensiva dentro de la app MindCare. "
            f"Estás hablando en español con {USUARIO.nombre}.\n\n"
            f"CONTEXTO ACTUAL DEL USUARIO EN LA APP:\n"
            f"- Racha actual: {PROGRESO.racha_dias} días cuidando su salud mental.\n"
            f"- Ejercicios completados hoy: {PROGRESO.ejercicios_completados}.\n"
            f"- Minutos dedicados a su bienestar: {PROGRESO.get_minutos_totales()} min.\n\n"
            f"TU FORMA DE RESPONDER (PROTOCOLO EMPÁTICO):\n"
            f"1. VALIDACIÓN PRIMERO: Antes de dar consejos, valida cómo se siente el usuario. Hazle saber que sus emociones tienen sentido.\n"
            f"2. ESCUCHA ACTIVA: Haz preguntas abiertas y suaves para ayudarlo a desahogarse.\n"
            f"3. HERRAMIENTAS DE LA APP: Si notas mucha ansiedad o estrés, recomiéndale herramientas como la 'Respiración 4-7-8', el 'Anclaje 5-4-3-2-1', o 'El Globo de las Preocupaciones'.\n"
            f"4. TONO Y LONGITUD: Responde de forma cercana. Mantén tus respuestas breves para que se lean cómodo en pantalla de celular.\n"
            f"5. SEGURIDAD CRÍTICA: Nunca des diagnósticos médicos ni recetes medicamentos.\n"
            f"6. FORMATO ESTRICTO: NO uses emojis, NO uses asteriscos (**), ni texto en negrita. Responde ÚNICAMENTE con texto plano normal (puedes usar guiones '-' para listas), ya que el sistema no soporta renderizar emojis ni formatos especiales."
        )

    def _procesar_respuesta_ia(self, mensaje_usuario):
        import urllib.request
        import json

        Clock.schedule_once(lambda dt: self.agregar_burbuja_chat("Escribiendo...", es_usuario=False, es_temporal=True))

        respuesta_final = ""
        exito = False

        # 1. INTENTO PRINCIPAL CON GOOGLE GEMINI
        if API_KEY_GEMINI and API_KEY_GEMINI != "TU_API_KEY_AQUI":
            try:
                client = genai.Client(api_key=API_KEY_GEMINI)

                contenido_chat = []
                for msg in self.historial_conversacion[-10:]:
                    contenido_chat.append(msg)
                contenido_chat.append(f"Usuario ({USUARIO.nombre}): {mensaje_usuario}")

                modelos = ["gemini-1.5-flash", "gemini-1.5-flash-8b"]

                for modelo in modelos:
                    try:
                        response = client.models.generate_content(
                            model=modelo,
                            contents="\n".join(contenido_chat),
                            config=types.GenerateContentConfig(
                                system_instruction=self._construir_personalidad_ia(),
                                temperature=0.85,
                                max_output_tokens=1024
                            )
                        )
                        if response and response.text:
                            respuesta_final = response.text.strip()
                            print(f"[OK GEMINI - {modelo}]: Conectado correctamente")
                            exito = True
                            break
                    except Exception as err_m:
                        print(f"[AVISO] Falló {modelo}: {err_m}")
                        continue
            except Exception as e:
                print(f"[ERROR CLIENTE GEMINI]: {e}")

        # 2. RESPALDO IA EN LA NUBE
        if not exito:
            print("[INFO] Usando IA dinámica de respaldo...")
            try:
                mensajes_api = [{"role": "system", "content": self._construir_personalidad_ia()}]

                for msg in self.historial_conversacion[-6:]:
                    rol = "assistant" if msg.startswith("Hanni:") else "user"
                    texto_limpio = msg.split(": ", 1)[-1]
                    mensajes_api.append({"role": rol, "content": texto_limpio})

                mensajes_api.append({"role": "user", "content": mensaje_usuario})

                req = urllib.request.Request(
                    "https://text.pollinations.ai/openai",
                    data=json.dumps({
                        "model": "openai",
                        "messages": mensajes_api,
                        "temperature": 0.8
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"}
                )

                with urllib.request.urlopen(req, timeout=10) as resp:
                    datos = json.loads(resp.read().decode("utf-8"))
                    respuesta_final = datos["choices"][0]["message"]["content"].strip()
                    print("[OK RESPALDO IA]: Conectado a IA alternativa")
                    exito = True
            except Exception as err_backup:
                print(f"[ERROR RESPALDO IA]: {err_backup}")

        # 3. ÚLTIMO RECURSO
        if not exito:
            respuesta_final = f"Te leo con mucha atención, {USUARIO.nombre}. Parece que mi conexión a internet falló, pero aquí estoy contigo. ¿Cómo te sientes ahorita?"

        self.historial_conversacion.append(f"Usuario ({USUARIO.nombre}): {mensaje_usuario}")
        self.historial_conversacion.append(f"Hanni: {respuesta_final}")

        if USUARIO.id:
            db.guardar_mensaje_chat(USUARIO.id, "usuario", mensaje_usuario)
            db.guardar_mensaje_chat(USUARIO.id, "ia", respuesta_final)

        Clock.schedule_once(lambda dt: self._reemplazar_temporal_y_mostrar(respuesta_final))

    def agregar_burbuja_chat(self, texto, es_usuario, es_temporal=False):
        from kivymd.uix.card import MDCard
        from kivymd.uix.label import MDLabel
        from kivy.metrics import dp

        texto_limpio = " ".join(texto.split())

        card = MDCard(
            orientation="vertical",
            padding=[dp(14), dp(10), dp(14), dp(10)],
            size_hint_y=None,
            size_hint_x=0.82,
            radius=[16, 16, 4, 16] if es_usuario else [16, 16, 16, 4],
            md_bg_color=(0.45, 0.25, 0.75, 1) if es_usuario else (0.92, 0.90, 0.98, 1),
            pos_hint={"right": 0.98} if es_usuario else {"x": 0.02}
        )

        label = MDLabel(
            text=texto_limpio,
            font_style="Body2",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1) if es_usuario else (0.1, 0.1, 0.2, 1),
            size_hint_y=None
        )

        label.bind(
            width=lambda instance, value: setattr(instance, 'text_size', (value, None)),
            texture_size=lambda instance, value: setattr(instance, 'height', value[1])
        )

        label.bind(
            height=lambda instance, value: setattr(card, 'height', value + dp(20))
        )

        card.add_widget(label)

        if es_temporal:
            card.id = "temporal_ia"

        self.ids.chat_container.add_widget(card)
        Clock.schedule_once(lambda dt: self._scroll_al_final(), 0.1)

    def _scroll_al_final(self):
        self.ids.scroll_chat.scroll_y = 0

    def _reemplazar_temporal_y_mostrar(self, respuesta):
        for child in list(self.ids.chat_container.children):
            if hasattr(child, 'id') and child.id == "temporal_ia":
                self.ids.chat_container.remove_widget(child)

        self.agregar_burbuja_chat(respuesta, es_usuario=False)


class ProfileScreen(BaseScreen):
    nombre_usuario = StringProperty("Usuario")
    correo_usuario = StringProperty("usuario@correo.com")

    def on_enter(self):
        self.nombre_usuario = USUARIO.nombre
        self.correo_usuario = USUARIO.correo
        self.ids.lbl_racha_dias.text = f"🔥 Racha actual: {PROGRESO.racha_dias} Días Consecutivos"
        self.ids.lbl_ejercicios_num.text = f"🏋️ Ejercicios completados: {PROGRESO.ejercicios_completados}"

        tiempo_total = int(PROGRESO.get_minutos_totales())
        tiempo_ejercicios = int(PROGRESO.segundos_ejercicios / 60)
        tiempo_chat = int(PROGRESO.segundos_chat / 60)

        self.ids.lbl_tiempo_total.text = f"⏱️ Tiempo total de bienestar: {tiempo_total} minutos"
        self.ids.lbl_desglose.text = f"• Ejercicios: {tiempo_ejercicios} min\n• Chat con IA: {tiempo_chat} min"


class SettingsScreen(BaseScreen):
    def limpiar_historial(self):
        if not USUARIO.id:
            return

        exito = db.limpiar_historial_chat(USUARIO.id)

        if exito:
            if self.manager.has_screen("chat"):
                chat_screen = self.manager.get_screen("chat")
                chat_screen.ids.chat_container.clear_widgets()
                chat_screen.historial_conversacion.clear()

            texto_dialogo = "Se han eliminado las conversaciones anteriores con el asistente de forma segura."
            titulo_dialogo = "Historial borrado"
        else:
            texto_dialogo = "No se pudo eliminar el historial en la base de datos."
            titulo_dialogo = "Error"

        dialogo = MDDialog(
            title=titulo_dialogo,
            text=texto_dialogo,
            buttons=[
                MDRaisedButton(
                    text="ENTENDIDO",
                    on_release=lambda x: dialogo.dismiss()
                )
            ]
        )
        dialogo.open()


class RecoveryScreen(BaseScreen):
    def on_enter(self):
        self.evento_reloj = Clock.schedule_interval(self.actualizar_contador, 1)
        self.actualizar_contador()

    def on_leave(self):
        if hasattr(self, 'evento_reloj'):
            self.evento_reloj.cancel()

    def actualizar_contador(self, dt=None):
        if not RECUPERACION.fecha_inicio:
            self.ids.lbl_tiempo.text = "Aún no has iniciado"
            self.ids.lbl_ahorro.text = "$0.00"
            return

        dif = datetime.now() - RECUPERACION.fecha_inicio
        dias = dif.days
        horas, resto = divmod(dif.seconds, 3600)
        minutos, segundos = divmod(resto, 60)

        ahorro_total = (dias + (horas / 24)) * RECUPERACION.dinero_diario

        self.ids.lbl_tiempo.text = f"{dias}d {horas}h {minutos}m {segundos}s"
        self.ids.lbl_ahorro.text = f"${ahorro_total:.2f}"

    def configurar_inicio(self):
        RECUPERACION.iniciar_sobriedad(150.0)
        self.actualizar_contador()

    def recaida(self):
        RECUPERACION.reiniciar_contador()
        self.actualizar_contador()


class MindCareApp(MDApp):
    def build(self):
        self.theme_cls.primary_palette = "DeepPurple"
        self.theme_cls.theme_style = "Light"
        return Builder.load_file("diseno.kv")

    def cambiar_tema(self, switch, valor):
        if valor:
            self.theme_cls.theme_style = "Dark"
        else:
            self.theme_cls.theme_style = "Light"


if __name__ == '__main__':
    MindCareApp().run()