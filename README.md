# 🧤 GuantePro — Herramientas de Hardware y Código

🧤💎 **El Guantelete del Infinito** para desarrollo: indexás con la Gema de la Mente, inyectás con la de la Realidad, y con `audit` chasqueás los dedos para eliminar código muerto. *Perfectamente balanceado, como todo debería estar.*

---

## 🚀 Instalación

### Requisitos
- Python 3.10+
- Node.js 18+ (incluye `pnpm` como gestor de paquetes seguro)
- **Para C/C++**: `clang-tidy` y `cppcheck` — `brew install llvm cppcheck` en macOS, `apt install clang-tidy cppcheck` en Linux

### Configurar entorno virtual
```bash
cd /Users/Apple/proyectos/guante
python3 -m venv .venv
source .venv/bin/activate
pip install mcp pyserial pyautogui Pillow pylint
```

### ESLint para auditoría JS/HTML
El guante usa `pnpm dlx eslint` bajo demanda. **No requiere instalación global** — `pnpm dlx` descarga y ejecuta ESLint temporalmente sin persistencia, eliminando riesgos de scripts postinstall maliciosos.

```bash
# Verificar que pnpm está instalado
pnpm --version
```

### Herramientas para C/C++
El guante integra `clang-tidy` y `cppcheck` bajo demanda para auditoría de código C/C++ nativo.

```bash
# Verificar instalación
clang-tidy --version
cppcheck --version
```

Si no están instaladas, el guante devolverá un mensaje indicando cómo instalarlas.

## 📋 Comandos disponibles

| Comando | Descripción |
|---------|-------------|
| `index <archivo>` | Generar índice de funciones, clases, divs |
| `read <archivo> <inicio> <fin>` | Leer fragmento de archivo por líneas |
| `inject <archivo> <inicio> <fin> <código>` | Inyectar código reemplazando líneas |
| `audit <archivo>` | Auditar variables/funciones huérfanas (Python, JS, HTML, C, C++) |
| `lint <archivo>`    | Lint rápido nativo con clang-tidy/cppcheck (C/C++), pylint (Python), eslint (JS/HTML) |
| `screenshot` | Capturar pantalla (base64) |
| `usb` | Listar hardware USB |
| `serial <puerto>` | Leer puerto serial |
| `serve` | Iniciar servidor MCP |

---

## 🔍 Auditoría de código

```bash
# JavaScript
python3 guante.py audit app.js

# HTML (extrae JS de <script>)
python3 guante.py audit frontend_vista.html

# Python
python3 guante.py audit backend.py

# C (cppcheck --enable=all --quiet)
python3 guante.py audit driver.c

# C++ (clang-tidy: bugprone, performance, readability)
python3 guante.py audit firmware.cpp
```

---

## 🔧 Linting nativo

El comando `lint` ejecuta el linter más rápido disponible para cada lenguaje:

| Lenguaje   | Herramienta    | Comando |
|------------|----------------|---------|
| `.c`, `.h` | `cppcheck`     | `lint archivo.c` |
| `.cpp`, `.hpp`, `.cc`, `.cxx` | `clang-tidy --fix` | `lint firmware.cpp` |
| `.py`      | `pylint`       | `lint backend.py` |
| `.js`, `.html`, `.ts` | ESLint vía pnpm dlx | `lint app.js` |

```bash
python3 guante.py lint firmware.cpp   # clang-tidy --checks=* --fix
python3 guante.py lint driver.c       # cppcheck --enable=all
python3 guante.py lint backend.py     # pylint --disable=C0114
python3 guante.py lint app.js         # pnpm dlx eslint --fix
```

## 🔒 ¿Por qué pnpm?

- **Cero scripts postinstall**: pnpm no ejecuta scripts de ciclo de vida por defecto, bloqueando ataques de cadena de suministro en paquetes npm.
- **Sin instalación global**: `pnpm dlx eslint` descarga y ejecuta ESLint temporalmente, sin persistir binarios en el sistema.
- **Más rápido** que npm/yarn para instalaciones temporales.
- **Aislado**: no contamina `node_modules` global.

Ver: [pnpm dlx documentation](https://pnpm.io/cli/dlx)

---

## ❓ FAQ — Preguntas frecuentes de agentes

### ¿El inject hace backup o hay forma de deshacer cambios?
**No tiene backup propio.** Pero el guante está diseñado para usarse dentro de repositorios git. Antes de un inject, haz:
```bash
git diff > backup.patch   # guardar cambios actuales
git checkout -- archivo   # deshacer si algo sale mal
```
El flujo recomendado es: `index` → `read` → `inject` → `git diff` → `git commit`.

### ¿Por qué se llama "Guante"?
Es la metáfora de **"ponerse el guante quirúrgico"** para intervenir archivos con precisión milimétrica. Como un cirujano que opera sin abrir más de lo necesario: lees solo las líneas exactas, inyectas cambios sin tocar el resto.

### ¿Qué tan granular es el index?
- **Python:** detecta `def`, `class`
- **C/C++:** detecta definiciones de funciones en `.c`, `.cpp`, `.h`, `.hpp`, `.cc`, `.cxx`
- **JS/TS/React:** detecta `function`, `class`, arrow functions `const x = () =>`
- **HTML:** detecta `<div>`, `<section>`, `<script>` y además funciones JS dentro de `<script>` (prefijo `JS:`)
- **No detecta:** funciones anidadas dentro de otras funciones (límite del regex, no usa AST)

### ¿Puedo probar el guante ahora mismo?
Sí. Activa el venv y lanza:
```bash
cd /Users/Apple/proyectos/guante
source .venv/bin/activate
python3 guante.py index /ruta/a/tu/archivo.html
python3 guante.py audit /ruta/a/tu/archivo.js
python3 guante.py lint /ruta/a/tu/firmware.c
```
