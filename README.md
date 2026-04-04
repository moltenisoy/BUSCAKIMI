# Image & Video Downloader Pro

Aplicación de escritorio para Windows que busca y descarga imágenes y videos desde múltiples motores de búsqueda de forma automática y secuencial.

## Características

### Descarga de Imágenes
- **6 Motores de búsqueda**: Google, Bing, Yandex, DuckDuckGo, Brave y Startpage
- Búsqueda secuencial automática
- Filtros por formato (JPG, PNG, GIF, WebP, BMP)
- Filtros por dimensiones (ancho/alto mínimo y máximo)
- Filtros por tamaño de archivo (KB)
- Eliminación de duágenes automática

### Descarga de Videos
- **6 Fuentes de video**: YouTube, Vimeo, Dailymotion, Archive.org, PeerTube, Bing Videos
- Filtros por formato (MP4, WebM, MKV, AVI, MOV, FLV, WMV)
- Filtros por duración (segundos)
- Filtros por tamaño de archivo (MB)
- Integración con yt-dlp para descarga de videos

### Interfaz
- **Pestañas separadas** para imágenes y videos
- Diseño centrado y limpio
- Contador dinámico en tiempo real
- Registro de actividad con colores
- Botones de INICIAR y DETENER
- Interfaz responsiva (no se bloquea)

## Estructura del Proyecto

```
image_downloader/
├── main.py                    # Punto de entrada principal
├── gui.py                     # Interfaz gráfica con pestañas
├── search_engines.py          # Motores de búsqueda de imágenes (6)
├── video_search_engines.py    # Motores de búsqueda de videos (6)
├── downloader.py              # Lógica de descarga de imágenes
├── video_downloader.py        # Lógica de descarga de videos
├── utils.py                   # Funciones auxiliares
├── requirements.txt           # Dependencias de Python
├── INSTALAR.bat               # Script de instalación de dependencias
├── INICIAR.bat                # Script para iniciar la aplicación
└── README.md                  # Este archivo
```

## Instalación Rápida

### Opción 1: Usar el instalador automático
1. Descarga y descomprime el proyecto
2. **Doble clic en `INSTALAR.bat`**
3. Espera a que termine la instalación
4. Elige si deseas iniciar la aplicación

### Opción 2: Instalación manual
```cmd
pip install -r requirements.txt
```

## Uso

### Iniciar la aplicación
- **Opción A**: Doble clic en `INICIAR.bat`
- **Opción B**: Ejecuta `python main.py`

### Descargar Imágenes
1. Ve a la pestaña "📷 Imágenes"
2. Ingresa palabras clave
3. Configura filtros (opcional)
4. Define cantidad mínima de imágenes
5. Haz clic en **INICIAR**

### Descargar Videos
1. Ve a la pestaña "🎬 Videos"
2. Ingresa palabras clave
3. Configura filtros de formato, duración y tamaño
4. Define cantidad mínima de videos
5. Haz clic en **INICIAR**

### Archivos descargados
- Las imágenes y videos se guardan en la **misma carpeta** donde está el programa
- Los nombres incluyen las palabras clave y un identificador único

## Motores de Búsqueda

### Imágenes (en orden de búsqueda)
1. **Google Images** - Mayor cobertura
2. **Bing Images** - Resultados variados
3. **Yandex Images** - Excelente para contenido internacional
4. **DuckDuckGo Images** - Motor privado
5. **Brave Search** - Motor independiente
6. **Startpage** - Resultados de Google con privacidad

### Videos (en orden de búsqueda)
1. **YouTube** - Mayor plataforma de video (vía invidious)
2. **Vimeo** - Videos de alta calidad
3. **Dailymotion** - Plataforma alternativa
4. **Archive.org** - Contenido de dominio público
5. **PeerTube** - Videos federados
6. **Bing Videos** - Búsqueda general

## Filtros Disponibles

### Imágenes
| Filtro | Opciones |
|--------|----------|
| Formatos | JPG, PNG, GIF, WebP, BMP |
| Ancho | Mínimo y máximo (píxeles) |
| Alto | Mínimo y máximo (píxeles) |
| Tamaño | Mínimo y máximo (KB) |

### Videos
| Filtro | Opciones |
|--------|----------|
| Formatos | MP4, WebM, MKV, AVI, MOV, FLV, WMV |
| Duración | Mínima y máxima (segundos) |
| Tamaño | Mínimo y máximo (MB) |

## Requisitos del Sistema

- **Sistema Operativo**: Windows 10/11 (64 bits)
- **Python**: 3.7 o superior
- **Memoria RAM**: 4 GB mínimo recomendado
- **Espacio en disco**: Dependiendo de las descargas
- **Conexión a Internet**: Requerida

## Dependencias

```
requests>=2.28.0
beautifulsoup4>=4.11.0
Pillow>=9.0.0
lxml>=4.9.0
yt-dlp>=2023.12.30
```

## Solución de Problemas

### "Python no está instalado"
- Descarga Python desde [python.org](https://python.org)
- **IMPORTANTE**: Marca "Add Python to PATH" durante la instalación
- Reinicia la computadora

### "Faltan dependencias"
- Ejecuta `INSTALAR.bat` como administrador
- O manualmente: `pip install -r requirements.txt`

### "No se encuentran imágenes"
- Prueba con palabras clave más generales
- Reduce la cantidad de filtros activos
- Verifica tu conexión a internet

### "Los videos no se descargan"
- Verifica que yt-dlp esté instalado: `pip install yt-dlp`
- Algunos videos pueden estar bloqueados por copyright
- Intenta con fuentes diferentes

### La aplicación se cierra inesperadamente
- Verifica que tienes Python 3.7 o superior
- Reinstala las dependencias
- Ejecuta desde la línea de comandos para ver errores: `python main.py`

## Notas Técnicas

- Las imágenes se validan por hash MD5 para evitar duplicados
- Las descargas usan timeouts para evitar bloqueos
- Se implementan delays entre requests para respetar los servidores
- La interfaz usa threading para mantenerse responsiva
- yt-dlp se usa para la descarga de videos de múltiples fuentes

## Advertencias Legales

- Respeta los derechos de autor de las imágenes y videos descargados
- Algunos contenidos pueden tener restricciones de uso
- El uso de esta herramienta es responsabilidad del usuario
- No uses esta herramienta para descargar contenido protegido sin permiso

## Licencia

Este proyecto es de código abierto. Úsalo bajo tu propia responsabilidad.

## Créditos

Desarrollado como proyecto de utilidad para descarga masiva de contenido multimedia.

---

**Versión**: 2.0  
**Última actualización**: 2024
