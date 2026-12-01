import mysql.connector
from mysql.connector import Error
from datetime import datetime

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "mindcare2_db"
}

def obtener_conexion():
    try:
        conexion = mysql.connector.connect(**DB_CONFIG)
        return conexion
    except Error as e:
        print(f"[ERROR MYSQL]: {e}")
        return None

# --- USUARIOS ---
def registrar_usuario(nombre, correo, password):
    conexion = obtener_conexion()
    if not conexion:
        return None
    try:
        cursor = conexion.cursor()
        sql = "INSERT INTO usuarios (nombre, correo, password) VALUES (%s, %s, %s)"
        cursor.execute(sql, (nombre, correo, password))
        usuario_id = cursor.lastrowid

        # Crear su registro inicial de progreso
        hoy = datetime.now().date()
        cursor.execute(
            "INSERT INTO progreso (usuario_id, racha_dias, ultima_fecha) VALUES (%s, 1, %s)",
            (usuario_id, hoy)
        )
        conexion.commit()
        return usuario_id
    except Error as e:
        print(f"[ERROR REGISTRO]: {e}")
        return None
    finally:
        cursor.close()
        conexion.close()

def verificar_login(correo, password):
    conexion = obtener_conexion()
    if not conexion:
        return None
    try:
        cursor = conexion.cursor(dictionary=True)
        sql = "SELECT id, nombre, correo FROM usuarios WHERE correo = %s AND password = %s"
        cursor.execute(sql, (correo, password))
        return cursor.fetchone()
    except Error as e:
        print(f"[ERROR LOGIN]: {e}")
        return None
    finally:
        cursor.close()
        conexion.close()

# --- PROGRESO ---
def obtener_progreso(usuario_id):
    conexion = obtener_conexion()
    if not conexion:
        return None
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT * FROM progreso WHERE usuario_id = %s", (usuario_id,))
        return cursor.fetchone()
    finally:
        cursor.close()
        conexion.close()

def actualizar_progreso(usuario_id, racha_dias, ultima_fecha, seg_ejercicios, seg_chat, completados):
    conexion = obtener_conexion()
    if not conexion:
        return
    try:
        cursor = conexion.cursor()
        sql = """
            UPDATE progreso 
            SET racha_dias = %s, ultima_fecha = %s, segundos_ejercicios = %s, 
                segundos_chat = %s, ejercicios_completados = %s
            WHERE usuario_id = %s
        """
        cursor.execute(sql, (racha_dias, ultima_fecha, seg_ejercicios, seg_chat, completados, usuario_id))
        conexion.commit()
    finally:
        cursor.close()
        conexion.close()

# --- DIARIO DE GRATITUD ---
def guardar_gratitud(usuario_id, contenido):
    conexion = obtener_conexion()
    if not conexion:
        return
    try:
        cursor = conexion.cursor()
        cursor.execute(
            "INSERT INTO diario_gratitud (usuario_id, contenido) VALUES (%s, %s)",
            (usuario_id, contenido)
        )
        conexion.commit()
    finally:
        cursor.close()
        conexion.close()

# --- RECUPERACIÓN ---
def obtener_recuperacion(usuario_id):
    conexion = obtener_conexion()
    if not conexion:
        return None
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT * FROM recuperacion WHERE usuario_id = %s", (usuario_id,))
        return cursor.fetchone()
    finally:
        cursor.close()
        conexion.close()

def guardar_recuperacion(usuario_id, fecha_inicio, dinero_diario=150.0):
    conexion = obtener_conexion()
    if not conexion:
        return
    try:
        cursor = conexion.cursor()
        sql = """
            INSERT INTO recuperacion (usuario_id, fecha_inicio, dinero_diario)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE fecha_inicio = VALUES(fecha_inicio), dinero_diario = VALUES(dinero_diario)
        """
        cursor.execute(sql, (usuario_id, fecha_inicio, dinero_diario))
        conexion.commit()
    finally:
        cursor.close()
        conexion.close()

# --- HISTORIAL DE CHAT ---
def guardar_mensaje_chat(usuario_id, emisor, mensaje):
    conexion = obtener_conexion()
    if not conexion:
        return
    try:
        cursor = conexion.cursor()
        cursor.execute(
            "INSERT INTO historial_chat (usuario_id, emisor, mensaje) VALUES (%s, %s, %s)",
            (usuario_id, emisor, mensaje)
        )
        conexion.commit()
    finally:
        cursor.close()
        conexion.close()

def obtener_historial_chat(usuario_id, limite=50):
    conexion = obtener_conexion()
    if not conexion:
        return []
    try:
        cursor = conexion.cursor(dictionary=True)
        sql = """
            SELECT emisor AS remitente, mensaje 
            FROM historial_chat 
            WHERE usuario_id = %s 
            ORDER BY id ASC 
            LIMIT %s
        """
        cursor.execute(sql, (usuario_id, limite))
        return cursor.fetchall()
    except Error as e:
        print(f"[ERROR DB HISTORIAL CHAT]: {e}")
        return []
    finally:
        cursor.close()
        conexion.close()

def limpiar_historial_chat(usuario_id):
    conexion = obtener_conexion()
    if not conexion:
        return False
    try:
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM historial_chat WHERE usuario_id = %s", (usuario_id,))
        conexion.commit()
        return True
    except Error as e:
        print(f"[ERROR DB LIMPIAR CHAT]: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

# --- REGISTRO DE ÁNIMO ---
def guardar_estado_animo(usuario_id, estado, nota=""):
    conexion = obtener_conexion()
    if not conexion:
        return False
    try:
        cursor = conexion.cursor()
        sql = "INSERT INTO registro_animo (usuario_id, estado, nota) VALUES (%s, %s, %s)"
        cursor.execute(sql, (usuario_id, estado, nota))
        conexion.commit()
        return True
    except Error as e:
        print(f"[ERROR DB ANIMO]: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

# Prueba rápida si ejecutas este archivo directamente
if __name__ == "__main__":
    conn = obtener_conexion()
    if conn and conn.is_connected():
        print("✅ Conexión exitosa a mindcare2_db")
        conn.close()