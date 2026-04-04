#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Video Downloader - Módulo de Descarga de Videos
Gestiona la descarga de videos con filtrado y validación
"""

import os
import sys
import re
import time
import hashlib
import subprocess
import threading
from urllib.parse import urlparse, unquote, parse_qs

# Asegurar importación correcta
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

from video_search_engines import get_all_video_engines


class VideoDownloader:
    """Gestor de descarga de videos"""
    
    def __init__(self, keywords, min_videos, filters, log_callback, counter_callback, 
                 status_callback, stop_check):
        self.keywords = keywords
        self.min_videos = min_videos
        self.filters = filters
        self.log = log_callback
        self.update_counter = counter_callback
        self.update_status = status_callback
        self.should_stop = stop_check
        
        self.downloaded_count = 0
        self.target_count = min_videos
        self.downloaded_urls = set()
        self.downloaded_hashes = set()
        
        # Directorio de descarga
        self.download_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Lock para thread safety
        self.lock = threading.Lock()
        
        # Verificar yt-dlp
        self.ytdlp_available = self._check_ytdlp()
        
    def _check_ytdlp(self):
        """Verifica si yt-dlp está disponible"""
        try:
            result = subprocess.run(['yt-dlp', '--version'], 
                                   capture_output=True, 
                                   text=True, 
                                   timeout=5)
            return result.returncode == 0
        except:
            return False
            
    def stop(self):
        """Señaliza que debe detenerse"""
        pass
        
    def download_all(self):
        """Ejecuta la descarga desde todos los motores"""
        if not self.ytdlp_available:
            self.log("ADVERTENCIA: yt-dlp no está instalado. Instálalo con: pip install yt-dlp", "WARNING")
            self.log("Se intentará descargar videos directos...", "INFO")
            
        self.log(f"Directorio de descarga: {self.download_dir}", "INFO")
        
        # Obtener todos los motores
        engines = get_all_video_engines()
        
        # Buscar en cada motor secuencialmente
        for engine_name, engine in engines.items():
            if self.should_stop():
                self.log("Descarga detenida por el usuario", "WARNING")
                break
                
            if self.downloaded_count >= self.target_count:
                self.log(f"Objetivo alcanzado: {self.downloaded_count} videos", "SUCCESS")
                break
                
            self.log(f"Buscando en {engine_name}...", "ENGINE")
            self.update_status(f"Buscando en {engine_name}...")
            
            try:
                # Calcular cuántos videos necesitamos de este motor
                remaining = self.target_count - self.downloaded_count
                # Pedir más para tener margen de filtrado
                search_count = min(remaining * 2, 50)
                
                results = engine.search(self.keywords, search_count)
                
                if not results:
                    self.log(f"No se encontraron resultados en {engine_name}", "WARNING")
                    continue
                    
                self.log(f"Encontrados {len(results)} videos en {engine_name}", "INFO")
                
                # Procesar resultados
                self.process_results(results, engine_name)
                
            except Exception as e:
                self.log(f"Error en {engine_name}: {str(e)}", "ERROR")
                continue
                
        # Resumen final
        self.update_counter(self.downloaded_count, self.target_count)
        
        if self.downloaded_count >= self.target_count:
            self.log(f"✓ Completado: {self.downloaded_count} videos descargados", "SUCCESS")
        elif self.should_stop():
            self.log(f"Detenido: {self.downloaded_count} videos descargados", "WARNING")
        else:
            self.log(f"Finalizado: {self.downloaded_count}/{self.target_count} videos (no se encontraron más)", "WARNING")
            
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
                if self.download_video(result, source):
                    with self.lock:
                        self.downloaded_count += 1
                        self.downloaded_urls.add(result.url)
                        self.update_counter(self.downloaded_count, self.target_count)
                        
            except Exception as e:
                continue
                
    def validate_pre_download(self, result):
        """Valida filtros que no requieren descargar el video"""
        # Validar duración si está disponible
        if self.filters.get('min_duration') and result.duration:
            if result.duration < self.filters['min_duration']:
                return False
                
        if self.filters.get('max_duration') and result.duration:
            if result.duration > self.filters['max_duration']:
                return False
                
        return True
        
    def download_video(self, result, source):
        """Descarga un video individual"""
        url = result.url
        
        try:
            # Usar yt-dlp si está disponible
            if self.ytdlp_available:
                return self._download_with_ytdlp(result, source)
            else:
                # Intentar descarga directa para URLs directas
                return self._download_direct(result, source)
                
        except Exception as e:
            self.log(f"Error descargando de {source}: {str(e)}", "ERROR")
            return False
            
    def _download_with_ytdlp(self, result, source):
        """Descarga usando yt-dlp"""
        url = result.url
        
        try:
            # Generar nombre de archivo
            safe_title = self._sanitize_filename(result.title)[:50]
            safe_keywords = "".join(c if c.isalnum() else "_" for c in self.keywords[:20])
            filename = f"{safe_keywords}_vid_{self.downloaded_count + 1:04d}_{safe_title}"
            
            # Determinar formato
            format_ext = 'mp4'  # default
            if self.filters.get('formats'):
                # Preferir mp4, luego webm
                if 'mp4' in self.filters['formats']:
                    format_ext = 'mp4'
                elif 'webm' in self.filters['formats']:
                    format_ext = 'webm'
                else:
                    format_ext = self.filters['formats'][0]
                    
            output_template = os.path.join(self.download_dir, f"{filename}.%(ext)s")
            
            # Construir comando yt-dlp
            cmd = [
                'yt-dlp',
                '--no-warnings',
                '--no-check-certificates',
                '--format', 'best[ext=mp4]/best[ext=webm]/best',
                '--output', output_template,
                '--retries', '3',
                '--fragment-retries', '3',
                '--timeout', '30',
            ]
            
            # Filtros de duración
            if self.filters.get('min_duration'):
                cmd.extend(['--match-filter', f"duration >= {self.filters['min_duration']}"])
            if self.filters.get('max_duration'):
                cmd.extend(['--match-filter', f"duration <= {self.filters['max_duration']}"])
                
            cmd.append(url)
            
            self.log(f"Descargando: {result.title[:50]}... desde {source}", "INFO")
            self.update_status(f"Descargando: {result.title[:40]}...")
            
            # Ejecutar yt-dlp
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            # Esperar con timeout
            try:
                stdout, stderr = process.communicate(timeout=300)
            except subprocess.TimeoutExpired:
                process.kill()
                self.log(f"Timeout descargando video", "WARNING")
                return False
                
            if process.returncode == 0:
                # Verificar que el archivo existe
                expected_file = output_template.replace('%(ext)s', format_ext)
                if os.path.exists(expected_file):
                    # Verificar tamaño si hay filtros
                    size_mb = os.path.getsize(expected_file) / (1024 * 1024)
                    
                    if self.filters.get('min_size_mb') and size_mb < self.filters['min_size_mb']:
                        os.remove(expected_file)
                        self.log(f"Video descartado por tamaño insuficiente ({size_mb:.1f} MB)", "WARNING")
                        return False
                        
                    if self.filters.get('max_size_mb') and size_mb > self.filters['max_size_mb']:
                        os.remove(expected_file)
                        self.log(f"Video descartado por tamaño excesivo ({size_mb:.1f} MB)", "WARNING")
                        return False
                        
                    self.log(f"✓ Video descargado: {filename}.{format_ext} ({size_mb:.1f} MB) desde {source}", "SUCCESS")
                    return True
                else:
                    # Buscar archivo con cualquier extensión
                    base_path = output_template.replace('.%(ext)s', '')
                    for ext in ['mp4', 'webm', 'mkv', 'avi']:
                        potential_file = f"{base_path}.{ext}"
                        if os.path.exists(potential_file):
                            size_mb = os.path.getsize(potential_file) / (1024 * 1024)
                            self.log(f"✓ Video descargado: {filename}.{ext} ({size_mb:.1f} MB) desde {source}", "SUCCESS")
                            return True
                            
                    self.log(f"No se encontró el archivo descargado", "WARNING")
                    return False
            else:
                error_msg = stderr.strip() if stderr else "Error desconocido"
                if "copyright" in error_msg.lower():
                    self.log(f"Video no disponible por restricciones de copyright", "WARNING")
                elif "private" in error_msg.lower():
                    self.log(f"Video privado o no disponible", "WARNING")
                else:
                    self.log(f"Error de yt-dlp: {error_msg[:100]}", "ERROR")
                return False
                
        except Exception as e:
            self.log(f"Error con yt-dlp: {str(e)}", "ERROR")
            return False
            
    def _download_direct(self, result, source):
        """Descarga directa para URLs de video directas"""
        import requests
        
        url = result.url
        
        # Solo intentar con URLs que parecen archivos de video directos
        video_extensions = ['.mp4', '.webm', '.mkv', '.avi', '.mov', '.flv', '.wmv']
        if not any(url.lower().endswith(ext) for ext in video_extensions):
            self.log(f"URL no es un video directo, se requiere yt-dlp: {url[:50]}...", "WARNING")
            return False
            
        try:
            session = requests.Session()
            session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            })
            
            # HEAD request para obtener info
            head_response = session.head(url, timeout=10, allow_redirects=True)
            
            content_type = head_response.headers.get('content-type', '').lower()
            content_length = head_response.headers.get('content-length')
            
            # Validar tipo de contenido
            if 'video' not in content_type and 'octet-stream' not in content_type:
                return False
                
            # Validar tamaño
            if content_length:
                size_mb = int(content_length) / (1024 * 1024)
                
                if self.filters.get('min_size_mb') and size_mb < self.filters['min_size_mb']:
                    return False
                if self.filters.get('max_size_mb') and size_mb > self.filters['max_size_mb']:
                    return False
                    
            # Descargar
            self.log(f"Descargando video directo desde {source}...", "INFO")
            
            response = session.get(url, timeout=60, stream=True)
            response.raise_for_status()
            
            # Determinar extensión
            ext = self._get_extension_from_url(url) or 'mp4'
            
            # Validar formato
            if self.filters.get('formats'):
                if ext not in self.filters['formats']:
                    return False
                    
            # Generar nombre
            safe_title = self._sanitize_filename(result.title)[:50]
            safe_keywords = "".join(c if c.isalnum() else "_" for c in self.keywords[:20])
            filename = f"{safe_keywords}_vid_{self.downloaded_count + 1:04d}_{safe_title}.{ext}"
            filepath = os.path.join(self.download_dir, filename)
            
            # Descargar en chunks
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if self.should_stop():
                        f.close()
                        os.remove(filepath)
                        return False
                    if chunk:
                        f.write(chunk)
                        
            # Verificar tamaño final
            final_size_mb = os.path.getsize(filepath) / (1024 * 1024)
            
            if self.filters.get('min_size_mb') and final_size_mb < self.filters['min_size_mb']:
                os.remove(filepath)
                return False
            if self.filters.get('max_size_mb') and final_size_mb > self.filters['max_size_mb']:
                os.remove(filepath)
                return False
                
            self.log(f"✓ Video descargado: {filename} ({final_size_mb:.1f} MB) desde {source}", "SUCCESS")
            return True
            
        except Exception as e:
            self.log(f"Error descarga directa: {str(e)}", "ERROR")
            return False
            
    def _sanitize_filename(self, filename):
        """Limpia un nombre de archivo"""
        if not filename:
            return "unknown"
        # Remover caracteres inválidos
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        # Remover espacios múltiples
        filename = re.sub(r'\s+', '_', filename)
        # Limitar longitud
        return filename.strip('_')
        
    def _get_extension_from_url(self, url):
        """Extrae extensión de la URL"""
        parsed = urlparse(url)
        path = unquote(parsed.path)
        
        if '.' in path:
            ext = path.split('.')[-1].lower()
            if ext in ['mp4', 'webm', 'mkv', 'avi', 'mov', 'flv', 'wmv']:
                return ext
        return None
