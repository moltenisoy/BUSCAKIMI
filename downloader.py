#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image Downloader - Módulo de Descarga
Gestiona la descarga de imágenes con filtrado y validación
"""

import os
import sys
import requests
import time
import hashlib
import threading
from urllib.parse import urlparse, unquote
from PIL import Image
from io import BytesIO

# Asegurar importación correcta
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

from search_engines import get_all_engines


class ImageDownloader:
    """Gestor de descarga de imágenes"""
    
    def __init__(self, keywords, min_images, filters, log_callback, counter_callback, 
                 status_callback, stop_check):
        self.keywords = keywords
        self.min_images = min_images
        self.filters = filters
        self.log = log_callback
        self.update_counter = counter_callback
        self.update_status = status_callback
        self.should_stop = stop_check
        
        self.downloaded_count = 0
        self.target_count = min_images
        self.downloaded_urls = set()
        self.downloaded_hashes = set()
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.google.com/'
        })
        
        # Directorio de descarga
        self.download_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Lock para thread safety
        self.lock = threading.Lock()
        
    def stop(self):
        """Señaliza que debe detenerse"""
        pass
        
    def download_all(self):
        """Ejecuta la descarga desde todos los motores"""
        self.log(f"Directorio de descarga: {self.download_dir}", "INFO")
        
        # Obtener todos los motores
        engines = get_all_engines()
        
        # Buscar en cada motor secuencialmente
        for engine_name, engine in engines.items():
            if self.should_stop():
                self.log("Descarga detenida por el usuario", "WARNING")
                break
                
            if self.downloaded_count >= self.target_count:
                self.log(f"Objetivo alcanzado: {self.downloaded_count} imágenes", "SUCCESS")
                break
                
            self.log(f"Buscando en {engine_name}...", "ENGINE")
            self.update_status(f"Buscando en {engine_name}...")
            
            try:
                # Calcular cuántas imágenes necesitamos de este motor
                remaining = self.target_count - self.downloaded_count
                # Pedir más del doble para tener margen de filtrado
                search_count = min(remaining * 3, 200)
                
                results = engine.search(self.keywords, search_count)
                
                if not results:
                    self.log(f"No se encontraron resultados en {engine_name}", "WARNING")
                    continue
                    
                self.log(f"Encontradas {len(results)} imágenes en {engine_name}", "INFO")
                
                # Procesar resultados
                self.process_results(results, engine_name)
                
            except Exception as e:
                self.log(f"Error en {engine_name}: {str(e)}", "ERROR")
                continue
                
        # Resumen final
        self.update_counter(self.downloaded_count, self.target_count)
        
        if self.downloaded_count >= self.target_count:
            self.log(f"✓ Completado: {self.downloaded_count} imágenes descargadas", "SUCCESS")
        elif self.should_stop():
            self.log(f"Detenido: {self.downloaded_count} imágenes descargadas", "WARNING")
        else:
            self.log(f"Finalizado: {self.downloaded_count}/{self.target_count} imágenes (no se encontraron más)", "WARNING")
            
    def process_results(self, results, source):
        """Procesa los resultados de un motor"""
        for result in results:
            if self.should_stop():
                return
                
            if self.downloaded_count >= self.target_count:
                return
                
            # Verificar duplicado por URL
            if result.url in self.downloaded_urls:
                continue
                
            # Validar filtros antes de descargar
            if not self.validate_pre_download(result):
                continue
                
            # Intentar descargar
            try:
                if self.download_image(result, source):
                    with self.lock:
                        self.downloaded_count += 1
                        self.downloaded_urls.add(result.url)
                        self.update_counter(self.downloaded_count, self.target_count)
                        
            except Exception:
                continue
                
    def validate_pre_download(self, result):
        """Valida filtros que no requieren descargar la imagen"""
        # Validar dimensiones si están disponibles
        if self.filters.get('min_width') and result.width:
            if result.width < self.filters['min_width']:
                return False
                
        if self.filters.get('max_width') and result.width:
            if result.width > self.filters['max_width']:
                return False
                
        if self.filters.get('min_height') and result.height:
            if result.height < self.filters['min_height']:
                return False
                
        if self.filters.get('max_height') and result.height:
            if result.height > self.filters['max_height']:
                return False
                
        return True
        
    def download_image(self, result, source):
        """Descarga una imagen individual"""
        url = result.url
        
        try:
            # Descargar con timeout
            response = self.session.get(url, timeout=15, stream=True)
            response.raise_for_status()
            
            # Verificar tipo de contenido
            content_type = response.headers.get('content-type', '').lower()
            
            # Validar formato por content-type
            if self.filters.get('formats'):
                valid_types = []
                if 'jpg' in self.filters['formats'] or 'jpeg' in self.filters['formats']:
                    valid_types.extend(['image/jpeg', 'image/jpg'])
                if 'png' in self.filters['formats']:
                    valid_types.append('image/png')
                if 'gif' in self.filters['formats']:
                    valid_types.append('image/gif')
                if 'webp' in self.filters['formats']:
                    valid_types.append('image/webp')
                if 'bmp' in self.filters['formats']:
                    valid_types.append('image/bmp')
                    
                if valid_types and not any(t in content_type for t in valid_types):
                    # Intentar detectar por extensión
                    ext = self._get_extension_from_url(url)
                    if ext not in self.filters['formats']:
                        return False
                        
            # Leer contenido
            content = response.content
            
            # Validar tamaño de archivo
            size_kb = len(content) / 1024
            
            if self.filters.get('min_size_kb'):
                if size_kb < self.filters['min_size_kb']:
                    return False
                    
            if self.filters.get('max_size_kb'):
                if size_kb > self.filters['max_size_kb']:
                    return False
                    
            # Verificar duplicado por hash
            img_hash = hashlib.md5(content).hexdigest()
            if img_hash in self.downloaded_hashes:
                return False
                
            # Abrir imagen para validar dimensiones reales
            try:
                img = Image.open(BytesIO(content))
                width, height = img.size
                
                # Validar dimensiones reales
                if self.filters.get('min_width'):
                    if width < self.filters['min_width']:
                        return False
                        
                if self.filters.get('max_width'):
                    if width > self.filters['max_width']:
                        return False
                        
                if self.filters.get('min_height'):
                    if height < self.filters['min_height']:
                        return False
                        
                if self.filters.get('max_height'):
                    if height > self.filters['max_height']:
                        return False
                        
                # Determinar extensión
                ext = self._get_extension(img.format, url)
                
                # Validar formato final
                if self.filters.get('formats'):
                    fmt = ext.lower().replace('jpeg', 'jpg').replace('.', '')
                    if fmt not in self.filters['formats']:
                        return False
                        
            except Exception:
                # No se pudo abrir como imagen
                return False
                
            # Generar nombre de archivo único
            filename = self._generate_filename(self.downloaded_count + 1, ext, img_hash)
            filepath = os.path.join(self.download_dir, filename)
            
            # Guardar archivo
            with open(filepath, 'wb') as f:
                f.write(content)
                
            # Registrar hash
            self.downloaded_hashes.add(img_hash)
            
            self.log(f"✓ Descargada: {filename} ({width}x{height}, {size_kb:.1f} KB) desde {source}", "SUCCESS")
            
            return True
            
        except requests.exceptions.Timeout:
            return False
        except requests.exceptions.RequestException:
            return False
        except Exception:
            return False
            
    def _get_extension(self, img_format, url):
        """Obtiene la extensión del archivo"""
        format_map = {
            'JPEG': 'jpg',
            'JPG': 'jpg',
            'PNG': 'png',
            'GIF': 'gif',
            'WEBP': 'webp',
            'BMP': 'bmp',
            'TIFF': 'tiff'
        }
        
        if img_format:
            ext = format_map.get(img_format.upper(), 'jpg')
        else:
            ext = self._get_extension_from_url(url) or 'jpg'
            
        return ext
        
    def _get_extension_from_url(self, url):
        """Extrae extensión de la URL"""
        parsed = urlparse(url)
        path = unquote(parsed.path)
        
        if '.' in path:
            ext = path.split('.')[-1].lower()
            if ext in ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp', 'tiff']:
                return ext
                
        return None
        
    def _generate_filename(self, index, ext, img_hash):
        """Genera un nombre de archivo único"""
        # Limpiar palabras clave para el nombre
        safe_keywords = "".join(c if c.isalnum() else "_" for c in self.keywords[:30])
        
        # Formato: keywords_001_hash.jpg
        filename = f"{safe_keywords}_{index:04d}_{img_hash[:8]}.{ext}"
        
        # Verificar que no exista
        filepath = os.path.join(self.download_dir, filename)
        counter = 1
        while os.path.exists(filepath):
            filename = f"{safe_keywords}_{index:04d}_{img_hash[:8]}_{counter}.{ext}"
            filepath = os.path.join(self.download_dir, filename)
            counter += 1
            
        return filename
