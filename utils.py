#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image & Video Downloader - Utilidades
Funciones auxiliares para validación y procesamiento
"""


def validate_positive_int(value):
    """Valida que un valor sea un entero positivo"""
    try:
        int_val = int(value)
        return int_val > 0
    except (ValueError, TypeError):
        return False


def validate_positive_float(value):
    """Valida que un valor sea un float positivo"""
    try:
        float_val = float(value)
        return float_val >= 0
    except (ValueError, TypeError):
        return False


def format_bytes(size_bytes):
    """Formatea bytes a unidades legibles"""
    if size_bytes == 0:
        return "0 B"
        
    units = ['B', 'KB', 'MB', 'GB']
    unit_index = 0
    size = float(size_bytes)
    
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
        
    return f"{size:.2f} {units[unit_index]}"


def clean_filename(filename):
    """Limpia un nombre de archivo de caracteres inválidos"""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename.strip()


def get_image_format_from_mime(mime_type):
    """Obtiene el formato de imagen desde el MIME type"""
    mime_map = {
        'image/jpeg': 'jpg',
        'image/jpg': 'jpg',
        'image/png': 'png',
        'image/gif': 'gif',
        'image/webp': 'webp',
        'image/bmp': 'bmp',
        'image/tiff': 'tiff',
        'image/svg+xml': 'svg'
    }
    return mime_map.get(mime_type.lower(), None)


def truncate_string(s, max_length=50, suffix='...'):
    """Trunca una cadena si excede la longitud máxima"""
    if len(s) <= max_length:
        return s
    return s[:max_length - len(suffix)] + suffix


class CircularBuffer:
    """Buffer circular para mantener un historial limitado"""
    
    def __init__(self, max_size=100):
        self.max_size = max_size
        self.buffer = []
        self.index = 0
        
    def add(self, item):
        """Añade un elemento al buffer"""
        if len(self.buffer) < self.max_size:
            self.buffer.append(item)
        else:
            self.buffer[self.index] = item
            self.index = (self.index + 1) % self.max_size
            
    def get_all(self):
        """Obtiene todos los elementos en orden"""
        if len(self.buffer) < self.max_size:
            return self.buffer[:]
        return self.buffer[self.index:] + self.buffer[:self.index]
        
    def __contains__(self, item):
        return item in self.buffer
        
    def __len__(self):
        return len(self.buffer)


class RateLimiter:
    """Limitador de tasa para controlar requests"""
    
    def __init__(self, min_interval=1.0):
        self.min_interval = min_interval
        self.last_request = 0
        
    def wait(self):
        """Espera el tiempo necesario antes de la siguiente request"""
        import time
        elapsed = time.time() - self.last_request
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request = time.time()


def parse_duration_to_seconds(duration_str):
    """Convierte una duración en formato string a segundos"""
    if not duration_str:
        return None
        
    duration_str = str(duration_str).strip()
    
    # Intentar convertir directamente si es un número
    try:
        return int(float(duration_str))
    except ValueError:
        pass
        
    # Patrones de tiempo
    import re
    
    # HH:MM:SS
    match = re.match(r'(\d+):(\d+):(\d+)', duration_str)
    if match:
        h, m, s = map(int, match.groups())
        return h * 3600 + m * 60 + s
        
    # MM:SS
    match = re.match(r'(\d+):(\d+)', duration_str)
    if match:
        m, s = map(int, match.groups())
        return m * 60 + s
        
    # Xh Ym Zs
    match = re.match(r'(?:(\d+)h)?\s*(?:(\d+)m)?\s*(?:(\d+)s)?', duration_str, re.IGNORECASE)
    if match:
        h = int(match.group(1) or 0)
        m = int(match.group(2) or 0)
        s = int(match.group(3) or 0)
        if h or m or s:
            return h * 3600 + m * 60 + s
            
    return None


def format_duration(seconds):
    """Formatea segundos a formato legible"""
    if not seconds:
        return "Desconocida"
        
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes}:{secs:02d}"
