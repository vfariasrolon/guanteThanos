from mcp.server.fastmcp import FastMCP
import subprocess
import serial
import time
import os
import re
import io
import base64
import argparse
import sys
import json

# ==========================================
# CONFIGURACIÓN INICIAL Y DEPENDENCIAS
# ==========================================
try:
    import pyautogui
    from PIL import Image
    HAS_VISION = True
except ImportError:
    HAS_VISION = False
    print("[AVISO] Librerías de visión no detectadas. La captura de pantalla estará inactiva.")

# Inicializamos el servidor MCP
mcp = FastMCP("GuantePro_Victor")

# ==========================================
# HERRAMIENTAS DE VISIÓN Y SISTEMA
# ==========================================

@mcp.tool()
def capturar_pantalla_analisis_frontend() -> str:
    """
    Toma una captura de pantalla completa y la devuelve en formato Base64 (Data URI).
    Útil para analizar problemas de layout CSS, flexbox, o UI en el navegador.
    """
    if not HAS_VISION:
        return "Error: Las librerías de visión no están activas en este servidor local."
    try:
        screenshot = pyautogui.screenshot()
        buffer = io.BytesIO()
        screenshot.save(buffer, format="PNG")
        imagen_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        return f"data:image/png;base64,{imagen_base64}"
    except Exception as e:
        return f"Error al capturar la pantalla: {str(e)}"

@mcp.tool()
def ejecutar_comando_terminal(comando: str, requiere_confirmacion: bool = True) -> str:
    """
    Ejecuta comandos bash en el sistema Ubuntu anfitrión.
    Perfecto para 'docker ps', revisar logs de postgresql, o listar archivos.
    """
    comandos_peligrosos = ["rm -rf", "mkfs", "reboot", "shutdown", "drop database"]
    if any(peligro in comando.lower() for peligro in comandos_peligrosos):
        return f"ALERTA: El comando '{comando}' está bloqueado por seguridad."

    if requiere_confirmacion:
        print(f"\n[ATENCIÓN] El agente de IA solicita ejecutar: {comando}")
        respuesta = input("¿Permitir ejecución? (y/n): ")
        if respuesta.lower() != 'y':
            return "El usuario denegó la ejecución en la terminal."

    try:
        resultado = subprocess.run(comando, shell=True, capture_output=True, text=True, timeout=15)
        if resultado.returncode == 0:
            return f"Ejecución exitosa:\n```bash\n{resultado.stdout}\n```"
        else:
            return f"Error en la ejecución:\n```bash\n{resultado.stderr}\n```"
    except Exception as e:
        return f"Fallo al ejecutar el comando: {str(e)}"

@mcp.tool()
def estado_dockers() -> str:
    """Devuelve un listado rápido de los contenedores Docker activos y sus puertos."""
    return ejecutar_comando_terminal("docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'", requiere_confirmacion=False)


# ==========================================
# HERRAMIENTAS DE HARDWARE Y RADIOFRECUENCIA
# ==========================================

@mcp.tool()
def listar_hardware_usb() -> str:
    """Escanea dispositivos USB físicos (ej. radios, SDR, cables seriales)."""
    return ejecutar_comando_terminal("lsusb", requiere_confirmacion=False)

@mcp.tool()
def leer_puerto_serial(puerto: str = "/dev/ttyUSB0", baudrate: int = 9600, timeout_segundos: int = 2) -> str:
    """
    Se conecta a un puerto COM/Serial y lee el buffer de entrada.
    Útil para diagnosticar tramas FSK, DTMF o revisar volcados hex de chips (ej. BK4829).
    """
    try:
        with serial.Serial(puerto, baudrate, timeout=timeout_segundos) as conexion:
            time.sleep(1)
            if conexion.in_waiting > 0:
                datos_crudos = conexion.read(conexion.in_waiting)
                try:
                    return f"Datos texto:\n```\n{datos_crudos.decode('utf-8')}\n```"
                except UnicodeDecodeError:
                    return f"Datos binarios (HEX):\n```\n{datos_crudos.hex()}\n```"
            return f"Puerto {puerto} abierto, pero sin datos de entrada."
    except Exception as e:
        return f"Error serial en {puerto}: {str(e)}"


# ==========================================
# HERRAMIENTAS DE EDICIÓN QUIRÚRGICA (MANEJO DE ARCHIVOS GIGANTES)
# ==========================================

@mcp.tool()
def generar_indice_codigo(ruta_archivo: str) -> str:
    """
    Escanea un archivo grande y devuelve un mapa con las funciones, clases o contenedores
    y sus respectivos números de línea. Soporta C, Python, JS, HTML y React.
    ÚSALO PRIMERO antes de intentar leer archivos completos.
    """
    if not os.path.exists(ruta_archivo):
        return f"Error: Archivo no encontrado -> {ruta_archivo}"

    patrones = {
        "Python": r"^\s*(def|class)\s+(\w+)",
        "JS_React": r"^\s*(?:export\s+)?(?:default\s+)?(?:const|let|var)?\s*(\w+)\s*=\s*(?:\([^)]*\)|[^=]*)\s*=>|^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+(\w+)|^\s*class\s+(\w+)",
        "C_CPP": r"^\s*(?:(?:static|inline)\s+)*(?:struct\s+)?(?:[a-zA-Z_][a-zA-Z0-9_]*\s+)+(?:\*\s*)?([a-zA-Z_][a-zA-Z0-9_]*)\s*\(",
        "HTML": r"<\s*(div|section|nav|header|footer|script|style)[^>]*(?:id=['\"]([^'\"]+)['\"]|class=['\"]([^'\"]+)['\"])?"
    }

    ext = os.path.splitext(ruta_archivo)[1].lower()
    if ext == '.py': patron = patrones["Python"]
    elif ext in ['.js', '.jsx', '.ts', '.tsx']: patron = patrones["JS_React"]
    elif ext in ['.c', '.cpp', '.h', '.hpp', '.cc', '.cxx']: patron = patrones["C_CPP"]
    elif ext in ['.html', '.htm']: patron = patrones["HTML"]
    else: return "Formato no soportado para indexación rápida por AST/Regex."

    indice = []
    try:
        with open(ruta_archivo, 'r', encoding='utf-8') as f:
            dentro_de_script = False
            patron_js = patrones["JS_React"]  # Por si el archivo es HTML y tiene <script>
            for i, linea in enumerate(f, 1):
                # Detectar entrada/salida de bloques <script> en HTML
                if ext in ['.html', '.htm']:
                    if re.search(r'<\s*script[^>]*>', linea, re.IGNORECASE):
                        dentro_de_script = True
                        indice.append(f"Línea {i:04d}: [script] -> {linea.strip()[:60]}")
                        continue
                    if dentro_de_script and re.search(r'<\s*/script\s*>', linea, re.IGNORECASE):
                        dentro_de_script = False
                        continue
                # Elegir patrón: JS dentro de script, o el patrón normal
                if dentro_de_script:
                    coincidencia = re.search(patron_js, linea)
                else:
                    coincidencia = re.search(patron, linea)
                if coincidencia:
                    nombres = [g for g in coincidencia.groups() if g]
                    if nombres:
                        nom = " ".join(nombres)
                        prefijo = "JS:" if dentro_de_script else ""
                        limpia = linea.strip()[:60] + "..." if len(linea.strip()) > 60 else linea.strip()
                        indice.append(f"Línea {i:04d}: [{prefijo}{nom}] -> {limpia}")
        if not indice: return "No se encontraron estructuras principales."
        return f"Índice de {ruta_archivo}:\n" + "\n".join(indice)
    except Exception as e:
        return f"Error al indexar: {str(e)}"

@mcp.tool()
def leer_fragmento_codigo(ruta_archivo: str, linea_inicio: int, linea_fin: int) -> str:
    """
    Lee únicamente las líneas especificadas de un archivo. 
    ÚSALO DESPUÉS de obtener el índice para leer el contexto exacto de la función a editar.
    """
    if not os.path.exists(ruta_archivo): return "Error: Archivo no encontrado."
    
    fragmento = []
    try:
        with open(ruta_archivo, 'r', encoding='utf-8') as f:
            for i, linea in enumerate(f, 1):
                if i >= linea_inicio and i <= linea_fin:
                    fragmento.append(f"{i}: {linea.rstrip()}")
                if i > linea_fin:
                    break
        return "\n".join(fragmento)
    except Exception as e:
        return f"Error al leer fragmento: {str(e)}"

@mcp.tool()
def inyectar_codigo_quirurgico(ruta_archivo: str, linea_inicio: int, linea_fin: int, nuevo_codigo: str) -> str:
    """
    Reemplaza un bloque de código exacto en un archivo basándose en números de línea.
    El 'nuevo_codigo' sustituirá todo lo que haya entre 'linea_inicio' y 'linea_fin' inclusive.
    Soporta secuencias de escape: \\n → salto de línea, \\t → tabulación, \\" → comilla doble.
    """
    if not os.path.exists(ruta_archivo): return "Error: Archivo no encontrado."
    
    print(f"\n[MODIFICACIÓN] El agente va a inyectar código en {ruta_archivo} (Líneas {linea_inicio}-{linea_fin})")
    
    try:
        with open(ruta_archivo, 'r', encoding='utf-8') as f:
            lineas = f.readlines()
            
        idx_inicio = linea_inicio - 1
        idx_fin = linea_fin
        
        # Procesar escapes literales para que \\n, \\t, etc. funcionen desde terminal
        codigo_procesado = nuevo_codigo.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"')
        
        lineas_nuevas = [linea + '\n' for linea in codigo_procesado.split('\n')]
        lineas = lineas[:idx_inicio] + lineas_nuevas + lineas[idx_fin:]
        
        with open(ruta_archivo, 'w', encoding='utf-8') as f:
            f.writelines(lineas)
            
        return f"Éxito: Archivo {ruta_archivo} modificado. Código inyectado de la línea {linea_inicio} a la {linea_fin}."
    except Exception as e:
        return f"Error al inyectar código: {str(e)}"



@mcp.tool()
def auditar_codigo(ruta_archivo: str) -> str:
    """
    Analiza un archivo de código con linters para detectar variables no usadas y funciones huérfanas.
    Soporta Python (pylint), JavaScript/TypeScript (eslint) y HTML (extrae JS de <script>).
    ÚSALO para limpiar código muerto sin revisar manualmente.
    """
    if not os.path.exists(ruta_archivo):
        return f"Error: Archivo no encontrado -> {ruta_archivo}"

    ext = os.path.splitext(ruta_archivo)[1].lower()

    if ext == '.py':
        cmd = f"pylint --disable=all --enable=W0611,W0612,W0613,W0614,W0621,W0622 {ruta_archivo}"
        try:
            resultado = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            salida = (resultado.stdout + resultado.stderr).strip()
            if not salida:
                return f"✅ Auditoría limpia: sin variables huérfanas ni código muerto en {ruta_archivo}"
            return f"🔍 Auditoría de {ruta_archivo}:\n{salida}"
        except subprocess.TimeoutExpired:
            return "Error: El análisis excedió el tiempo límite (30s)"
        except Exception as e:
            return f"Error al ejecutar el linter: {str(e)}"

    elif ext in ['.js', '.jsx', '.ts', '.tsx']:
        cmd = f"pnpm dlx eslint --no-config-lookup --format json --rule 'no-unused-vars: warn' --rule 'no-unused-expressions: warn' {ruta_archivo}"
        try:
            resultado = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            raw_stdout = (resultado.stdout or '').strip()
            raw_stderr = (resultado.stderr or '').strip()
            errores = '\n'.join([l for l in raw_stderr.split('\n') if 'error' in l.lower()])
            if errores and not raw_stdout:
                return f"Error al ejecutar ESLint:\n{raw_stderr}"
            if not raw_stdout:
                return f"✅ Auditoría limpia: sin variables huérfanas ni código muerto en {ruta_archivo}"
            report = json.loads(raw_stdout)
            issues = []
            for file_report in report:
                for msg in file_report.get('messages', []):
                    rule_id = msg.get('ruleId') or ''
                    if 'unused' not in rule_id and 'unused' not in msg.get('message', '').lower():
                        continue
                    issues.append(f"Línea {msg.get('line', '?')}:{msg.get('column', '?')} [{rule_id}] {msg.get('message', '')}")
            if not issues:
                return f"✅ Auditoría limpia: sin variables huérfanas ni código muerto en {ruta_archivo}"
            return f"🔍 Auditoría de {ruta_archivo}:\n" + "\n".join(issues)
        except subprocess.TimeoutExpired:
            return "Error: El análisis excedió el tiempo límite (30s)"
        except Exception as e:
            return f"Error al ejecutar el linter: {str(e)}"

    elif ext in ['.html', '.htm']:
        try:
            with open(ruta_archivo, 'r', encoding='utf-8') as f:
                lineas_html = f.readlines()
            js_lines = []
            line_map = {}
            dentro = False
            for i, linea in enumerate(lineas_html, 1):
                if re.search(r'<\s*script[^>]*>', linea, re.IGNORECASE):
                    dentro = True
                    continue
                if dentro and re.search(r'<\s*/script\s*>', linea, re.IGNORECASE):
                    dentro = False
                    continue
                if dentro:
                    js_line_num = len(js_lines) + 1
                    js_lines.append(linea.rstrip())
                    line_map[js_line_num] = i
            if not js_lines:
                return f"✅ Auditoría limpia: sin <script> en el HTML, nada que auditar en {ruta_archivo}"
            js_content = "\n".join(js_lines)
            cmd = [
                "npx", "eslint", "--no-config-lookup", "--format", "json",
                "--rule", "no-unused-vars: warn",
                "--rule", "no-unused-expressions: warn",
                "--stdin", "--stdin-filename", "audit_temp.js"
            ]
            resultado = subprocess.run(cmd, input=js_content, capture_output=True, text=True, timeout=30)
            raw_stdout = (resultado.stdout or '').strip()
            raw_stderr = (resultado.stderr or '').strip()
            errores = '\n'.join([l for l in raw_stderr.split('\n') if 'error' in l.lower()])
            if errores and not raw_stdout:
                return f"Error al ejecutar ESLint:\n{raw_stderr}"
            if not raw_stdout:
                return f"✅ Auditoría limpia: sin variables huérfanas ni código muerto en {ruta_archivo}"
            report = json.loads(raw_stdout)
            issues = []
            for file_report in report:
                for msg in file_report.get('messages', []):
                    rule_id = msg.get('ruleId') or ''
                    if 'unused' not in rule_id and 'unused' not in msg.get('message', '').lower():
                        continue
                    js_line = msg.get('line', 0)
                    html_line = line_map.get(js_line, '?')
                    issues.append(f"HTML Línea {html_line} (JS:{js_line}) [{rule_id}] {msg.get('message', '')}")
            if not issues:
                return f"✅ Auditoría limpia: sin variables huérfanas ni código muerto en {ruta_archivo}"
            return f"🔍 Auditoría de {ruta_archivo}:\n" + "\n".join(issues)
        except subprocess.TimeoutExpired:
            return "Error: El análisis excedió el tiempo límite (30s)"
        except Exception as e:
            return f"Error al ejecutar el linter: {str(e)}"
    elif ext in ['.c', '.h']:
        cmd = f"cppcheck --enable=all --quiet {ruta_archivo}"
        try:
            resultado = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            salida = resultado.stdout.strip()
            errores = resultado.stderr.strip()
            if not salida and not errores:
                return f"✅ Auditoría limpia: sin problemas en {ruta_archivo}"
            return f"🔍 Auditoría de {ruta_archivo}:\n{salida}\n{errores}"
        except FileNotFoundError:
            return "Error: cppcheck no está instalado. Instálalo con: sudo apt install cppcheck"
        except subprocess.TimeoutExpired:
            return "Error: El análisis excedió el tiempo límite (30s)"
        except Exception as e:
            return f"Error al ejecutar cppcheck: {str(e)}"

    elif ext in ['.cpp', '.cc', '.cxx', '.hpp']:
        cmd = f"clang-tidy {ruta_archivo} --checks='-*,bugprone-*,performance-*,readability-*'"
        try:
            resultado = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            salida = resultado.stdout.strip()
            errores = resultado.stderr.strip()
            if not salida and not errores:
                return f"✅ Auditoría limpia: sin problemas en {ruta_archivo}"
            return f"🔍 Auditoría de {ruta_archivo}:\n{salida}\n{errores}"
        except FileNotFoundError:
            return "Error: clang-tidy no está instalado. Instálalo con: sudo apt install clang-tidy"
        except subprocess.TimeoutExpired:
            return "Error: El análisis excedió el tiempo límite (30s)"
        except Exception as e:
            return f"Error al ejecutar clang-tidy: {str(e)}"

    else:
        return f"Formato no soportado. Solo C (.c,.h), C++ (.cpp,.cc,.hpp), Python (.py), JavaScript/TypeScript (.js,.ts,.jsx,.tsx) y HTML (.html,.htm)"

@mcp.tool()
def lint_codigo(ruta_archivo: str) -> str:
    """
    Ejecuta el linter nativo más rápido para cada lenguaje.
    C/C++: clang-tidy (C++) o cppcheck (C) con checks completos.
    Python: pylint. JavaScript/HTML: ESLint vía pnpm dlx.
    ÚSALO para revisar estilo y errores rápidamente.
    """
    if not os.path.exists(ruta_archivo):
        return f"Error: Archivo no encontrado -> {ruta_archivo}"

    ext = os.path.splitext(ruta_archivo)[1].lower()

    if ext == '.py':
        cmd = f"pylint --disable=C0114 {ruta_archivo}"
        try:
            resultado = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            salida = (resultado.stdout + resultado.stderr).strip()
            if not salida:
                return f"✅ Lint limpio: sin problemas en {ruta_archivo}"
            return f"🔧 Lint de {ruta_archivo}:\n{salida}"
        except FileNotFoundError:
            return "Error: pylint no está instalado. Instálalo con: pip install pylint"
        except subprocess.TimeoutExpired:
            return "Error: El análisis excedió el tiempo límite (30s)"
        except Exception as e:
            return f"Error al ejecutar pylint: {str(e)}"

    elif ext in ['.c', '.h']:
        cmd = f"cppcheck --enable=all {ruta_archivo}"
        try:
            resultado = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            salida = resultado.stdout.strip()
            errores = resultado.stderr.strip()
            if not salida and not errores:
                return f"✅ Lint limpio: sin problemas en {ruta_archivo}"
            return f"🔧 Lint de {ruta_archivo}:\n{salida}\n{errores}"
        except FileNotFoundError:
            return "Error: cppcheck no está instalado. Instálalo con: sudo apt install cppcheck"
        except subprocess.TimeoutExpired:
            return "Error: El análisis excedió el tiempo límite (30s)"
        except Exception as e:
            return f"Error al ejecutar cppcheck: {str(e)}"

    elif ext in ['.cpp', '.cc', '.cxx', '.hpp']:
        cmd = f"clang-tidy {ruta_archivo} --checks='*' --fix"
        try:
            resultado = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            salida = resultado.stdout.strip()
            errores = resultado.stderr.strip()
            if not salida and not errores:
                return f"✅ Lint limpio: sin problemas en {ruta_archivo}"
            return f"🔧 Lint de {ruta_archivo} (--fix aplicado):\n{salida}\n{errores}"
        except FileNotFoundError:
            return "Error: clang-tidy no está instalado. Instálalo con: sudo apt install clang-tidy"
        except subprocess.TimeoutExpired:
            return "Error: El análisis excedió el tiempo límite (30s)"
        except Exception as e:
            return f"Error al ejecutar clang-tidy: {str(e)}"

    elif ext in ['.js', '.jsx', '.ts', '.tsx']:
        cmd = f"pnpm dlx eslint --no-config-lookup --format json --fix {ruta_archivo}"
        try:
            resultado = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            raw_stdout = (resultado.stdout or '').strip()
            raw_stderr = (resultado.stderr or '').strip()
            if raw_stderr and not raw_stdout:
                return f"🔧 Lint de {ruta_archivo}:\n{raw_stderr}"
            if not raw_stdout:
                return f"✅ Lint limpio: sin problemas en {ruta_archivo}"
            try:
                report = json.loads(raw_stdout)
                issues = []
                for file_report in report:
                    for msg in file_report.get('messages', []):
                        issues.append(f"Línea {msg.get('line', '?')}:{msg.get('column', '?')} [{msg.get('ruleId', '')}] {msg.get('message', '')}")
                if not issues:
                    return f"✅ Lint limpio: sin problemas en {ruta_archivo}"
                return f"🔧 Lint de {ruta_archivo}:\n" + "\n".join(issues)
            except json.JSONDecodeError:
                return f"🔧 Lint de {ruta_archivo}:\n{raw_stdout}"
        except subprocess.TimeoutExpired:
            return "Error: El análisis excedió el tiempo límite (30s)"
        except Exception as e:
            return f"Error al ejecutar ESLint: {str(e)}"

    elif ext in ['.html', '.htm']:
        try:
            with open(ruta_archivo, 'r', encoding='utf-8') as f:
                lineas_html = f.readlines()
            js_lines = []
            line_map = {}
            dentro = False
            for i, linea in enumerate(lineas_html, 1):
                if re.search(r'<\s*script[^>]*>', linea, re.IGNORECASE):
                    dentro = True
                    continue
                if dentro and re.search(r'<\s*/script\s*>', linea, re.IGNORECASE):
                    dentro = False
                    continue
                if dentro:
                    js_line_num = len(js_lines) + 1
                    js_lines.append(linea.rstrip())
                    line_map[js_line_num] = i
            if not js_lines:
                return f"✅ Lint limpio: sin <script> en el HTML, nada que analizar en {ruta_archivo}"
            js_content = "\n".join(js_lines)
            cmd = [
                "npx", "eslint", "--no-config-lookup", "--format", "json",
                "--stdin", "--stdin-filename", "lint_temp.js"
            ]
            resultado = subprocess.run(cmd, input=js_content, capture_output=True, text=True, timeout=30)
            raw_stdout = (resultado.stdout or '').strip()
            raw_stderr = (resultado.stderr or '').strip()
            if raw_stderr and not raw_stdout:
                return f"🔧 Lint de {ruta_archivo}:\n{raw_stderr}"
            if not raw_stdout:
                return f"✅ Lint limpio: sin problemas en {ruta_archivo}"
            try:
                report = json.loads(raw_stdout)
                issues = []
                for file_report in report:
                    for msg in file_report.get('messages', []):
                        js_line = msg.get('line', 0)
                        html_line = line_map.get(js_line, '?')
                        issues.append(f"HTML Línea {html_line} (JS:{js_line}) [{msg.get('ruleId', '')}] {msg.get('message', '')}")
                if not issues:
                    return f"✅ Lint limpio: sin problemas en {ruta_archivo}"
                return f"🔧 Lint de {ruta_archivo}:\n" + "\n".join(issues)
            except json.JSONDecodeError:
                return f"🔧 Lint de {ruta_archivo}:\n{raw_stdout}"
        except subprocess.TimeoutExpired:
            return "Error: El análisis excedió el tiempo límite (30s)"
        except Exception as e:
            return f"Error al ejecutar ESLint: {str(e)}"

    else:
        return f"Formato no soportado. Solo Python (.py), C (.c,.h), C++ (.cpp,.cc,.hpp), JavaScript/TypeScript (.js,.ts,.jsx,.tsx) y HTML (.html,.htm)"


# MODO CLI (Para cuando se invoca directamente)
# ==========================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="GuantePro - Herramientas de hardware y edición quirúrgica")
    subparsers = parser.add_subparsers(dest="comando", help="Comandos disponibles")

    # --- Comando: index ---
    parser_index = subparsers.add_parser("index", help="Generar índice de un archivo")
    parser_index.add_argument("archivo", help="Ruta del archivo a indexar")

    # --- Comando: read ---
    parser_read = subparsers.add_parser("read", help="Leer fragmento de archivo por líneas")
    parser_read.add_argument("archivo", help="Ruta del archivo")
    parser_read.add_argument("inicio", type=int, help="Línea de inicio")
    parser_read.add_argument("fin", type=int, help="Línea de fin")

    # --- Comando: inject ---
    parser_inject = subparsers.add_parser("inject", help="Inyectar código reemplazando líneas")
    parser_inject.add_argument("archivo", help="Ruta del archivo")
    parser_inject.add_argument("inicio", type=int, help="Línea de inicio")
    parser_inject.add_argument("fin", type=int, help="Línea de fin")
    parser_inject.add_argument("codigo", nargs='?', help="Nuevo código a inyectar (entre comillas)")
    parser_inject.add_argument("--file", help="Leer código desde un archivo en lugar de argumento")
    parser_inject.add_argument("--stdin", action="store_true", help="Leer código desde stdin")

    # --- Comando: screenshot ---
    parser_shot = subparsers.add_parser("screenshot", help="Capturar pantalla (base64)")

    # --- Comando: usb ---
    parser_usb = subparsers.add_parser("usb", help="Listar hardware USB")

    # --- Comando: serial ---
    parser_serial = subparsers.add_parser("serial", help="Leer puerto serial")
    parser_serial.add_argument("puerto", help="Puerto serial (ej: /dev/ttyUSB0)")
    parser_serial.add_argument("--baudrate", type=int, default=9600, help="Baudrate (default: 9600)")
    parser_serial.add_argument("--timeout", type=int, default=2, help="Timeout en segundos (default: 2)")

    # --- Comando: serve (modo servidor MCP) ---
    parser_serve = subparsers.add_parser("serve", help="Iniciar servidor MCP")
    parser_serve.add_argument("--port", type=int, default=8765, help="Puerto del servidor (default: 8765)")


    # --- Comando: audit ---
    parser_audit = subparsers.add_parser("audit", help="Auditar código (variables/funciones huérfanas)")
    parser_audit.add_argument("archivo", help="Ruta del archivo a auditar")

    # --- Comando: lint ---
    parser_lint = subparsers.add_parser("lint", help="Lint rápido nativo (cppcheck/clang-tidy/pylint/eslint)")
    parser_lint.add_argument("archivo", help="Ruta del archivo a analizar")

    args = parser.parse_args()

    if args.comando == "index":
        print(generar_indice_codigo(args.archivo))
    elif args.comando == "read":
        print(leer_fragmento_codigo(args.archivo, args.inicio, args.fin))
    elif args.comando == "inject":
        codigo = args.codigo
        if args.file:
            with open(args.file, 'r', encoding='utf-8') as f:
                codigo = f.read()
        elif args.stdin:
            codigo = sys.stdin.read()
        if not codigo:
            print("Error: Debe proporcionar código, --file o --stdin")
        else:
            print(inyectar_codigo_quirurgico(args.archivo, args.inicio, args.fin, codigo))
    elif args.comando == "screenshot":
        print(capturar_pantalla_analisis_frontend())
    elif args.comando == "usb":
        print(listar_hardware_usb())
    elif args.comando == "serial":
        print(leer_puerto_serial(args.puerto, args.baudrate, args.timeout))
    elif args.comando == "audit":
        print(auditar_codigo(args.archivo))

    elif args.comando == "lint":
        print(lint_codigo(args.archivo))

    elif args.comando == "serve":
        print("===================================================")
        print(" Iniciando Servidor MCP: Guante de Hardware y Código ")
        print("===================================================")
        mcp.run()
    else:
        # Si no se pasa comando, iniciar servidor MCP por defecto (compatibilidad)
        print("===================================================")
        print(" Iniciando Servidor MCP: Guante de Hardware y Código ")
        print("===================================================")
        print("Tip: Usa 'python3 guante.py serve' para MCP o 'python3 guante.py --help' para CLI")
        mcp.run()