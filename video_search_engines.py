#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Video Downloader - Módulos de Búsqueda de Videos
Implementa búsquedas en múltiples fuentes de video
"""

import requests
import time
import re
import json
import urllib.parse
from bs4 import BeautifulSoup
from urllib.parse import quote_plus, urlparse


class VideoSearchResult:
    """Clase para normalizar resultados de búsqueda de video"""
    def __init__(self, url, source, title=None, duration=None, size_mb=None, thumbnail=None):
        self.url = url
        self.source = source
        self.title = title or "Unknown"
        self.duration = duration  # en segundos
        self.size_mb = size_mb
        self.thumbnail = thumbnail
        
    def __repr__(self):
        return f"VideoSearchResult(url={self.url[:50]}..., source={self.source}, title={self.title})"


class BaseVideoSearchEngine:
    """Clase base para motores de búsqueda de video"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
        })
        
    def search(self, keywords, num_results=20):
        """Método a implementar en cada motor"""
        raise NotImplementedError
        
    def _parse_duration(self, duration_str):
        """Convierte string de duración a segundos"""
        if not duration_str:
            return None
            
        # Formatos: "3:45", "1:23:45", "3m 45s", etc.
        patterns = [
            r'^(\d+):(\d+):(\d+)$',  # 1:23:45
            r'^(\d+):(\d+)$',         # 3:45
            r'^(\d+)h\s*(\d+)m$',     # 1h 30m
            r'^(\d+)m\s*(\d+)s$',     # 3m 45s
        ]
        
        duration_str = duration_str.strip()
        
        for pattern in patterns:
            match = re.match(pattern, duration_str)
            if match:
                groups = match.groups()
                if len(groups) == 3:
                    return int(groups[0]) * 3600 + int(groups[1]) * 60 + int(groups[2])
                elif len(groups) == 2:
                    return int(groups[0]) * 60 + int(groups[1])
                    
        # Intentar extraer números
        numbers = re.findall(r'\d+', duration_str)
        if len(numbers) >= 2:
            return int(numbers[0]) * 60 + int(numbers[1])
        elif len(numbers) == 1:
            return int(numbers[0])
            
        return None


class YouTubeSearchEngine(BaseVideoSearchEngine):
    """Motor de búsqueda de YouTube (a través de invidious)"""
    
    INVIDIOUS_INSTANCES = [
        'https://vid.puffyan.us',
        'https://y.com.sb',
        'https://invidious.snopyta.org',
        'https://inv.riverside.rocks',
        'https://iv.datura.network',
    ]
    
    def search(self, keywords, num_results=20):
        """Busca videos en YouTube"""
        results = []
        
        for instance in self.INVIDIOUS_INSTANCES:
            if len(results) >= num_results:
                break
                
            try:
                url = f"{instance}/api/v1/search?q={quote_plus(keywords)}&type=video"
                response = self.session.get(url, timeout=15)
                
                if response.status_code != 200:
                    continue
                    
                data = response.json()
                
                for item in data[:num_results]:
                    try:
                        video_id = item.get('videoId')
                        if not video_id:
                            continue
                            
                        title = item.get('title', 'Unknown')
                        duration = item.get('lengthSeconds')
                        
                        # URL directa del video
                        video_url = f"https://www.youtube.com/watch?v={video_id}"
                        
                        # Thumbnail
                        thumbnail = f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg"
                        
                        if video_url not in [r.url for r in results]:
                            results.append(VideoSearchResult(
                                url=video_url,
                                source='YouTube',
                                title=title,
                                duration=duration,
                                thumbnail=thumbnail
                            ))
                            
                    except Exception:
                        continue
                        
                if len(results) >= num_results:
                    break
                    
            except Exception:
                continue
                
        return results[:num_results]


class VimeoSearchEngine(BaseVideoSearchEngine):
    """Motor de búsqueda de Vimeo"""
    
    def search(self, keywords, num_results=20):
        """Busca videos en Vimeo"""
        results = []
        
        try:
            url = f"https://vimeo.com/search?q={quote_plus(keywords)}"
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Buscar videos en la página
            for item in soup.find_all('div', attrs={'data-vimeo-clip': True}):
                try:
                    clip_id = item.get('data-vimeo-clip')
                    if not clip_id:
                        continue
                        
                    # Extraer título
                    title_elem = item.find(['h2', 'h3', 'a'], class_=re.compile('title'))
                    title = title_elem.get_text(strip=True) if title_elem else f"Vimeo_{clip_id}"
                    
                    # URL del video
                    video_url = f"https://vimeo.com/{clip_id}"
                    
                    # Extraer duración si está disponible
                    duration_elem = item.find(class_=re.compile('duration'))
                    duration = None
                    if duration_elem:
                        duration = self._parse_duration(duration_elem.get_text(strip=True))
                        
                    if video_url not in [r.url for r in results]:
                        results.append(VideoSearchResult(
                            url=video_url,
                            source='Vimeo',
                            title=title,
                            duration=duration
                        ))
                        
                except Exception:
                    continue
                    
            # Buscar también en scripts
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string:
                    # Buscar clip IDs
                    clip_ids = re.findall(r'"clip_id":(\d+)', script.string)
                    for clip_id in clip_ids:
                        video_url = f"https://vimeo.com/{clip_id}"
                        if video_url not in [r.url for r in results]:
                            results.append(VideoSearchResult(
                                url=video_url,
                                source='Vimeo',
                                title=f"Vimeo_{clip_id}"
                            ))
                            
        except Exception:
            pass
            
        return results[:num_results]


class DailymotionSearchEngine(BaseVideoSearchEngine):
    """Motor de búsqueda de Dailymotion"""
    
    def search(self, keywords, num_results=20):
        """Busca videos en Dailymotion"""
        results = []
        
        try:
            # API pública de Dailymotion
            url = f"https://api.dailymotion.com/videos?search={quote_plus(keywords)}&limit={num_results}&fields=id,title,duration,thumbnail_url"
            
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            for item in data.get('list', []):
                try:
                    video_id = item.get('id')
                    title = item.get('title', 'Unknown')
                    duration = item.get('duration')
                    thumbnail = item.get('thumbnail_url')
                    
                    video_url = f"https://www.dailymotion.com/video/{video_id}"
                    
                    if video_url not in [r.url for r in results]:
                        results.append(VideoSearchResult(
                            url=video_url,
                            source='Dailymotion',
                            title=title,
                            duration=duration,
                            thumbnail=thumbnail
                        ))
                        
                except Exception:
                    continue
                    
        except Exception:
            pass
            
        return results[:num_results]


class ArchiveOrgSearchEngine(BaseVideoSearchEngine):
    """Motor de búsqueda de Archive.org (Internet Archive)"""
    
    def search(self, keywords, num_results=20):
        """Busca videos en Archive.org"""
        results = []
        
        try:
            # API de Archive.org
            url = f"https://archive.org/advancedsearch.php?q=title:({quote_plus(keywords)})+AND+mediatype:movies&fl[]=identifier&fl[]=title&fl[]=length&rows={num_results}&output=json"
            
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            for doc in data.get('response', {}).get('docs', []):
                try:
                    identifier = doc.get('identifier')
                    title = doc.get('title', 'Unknown')
                    duration = doc.get('length')
                    
                    if duration and isinstance(duration, str):
                        try:
                            duration = int(float(duration))
                        except:
                            duration = None
                            
                    video_url = f"https://archive.org/download/{identifier}/{identifier}.mp4"
                    
                    if video_url not in [r.url for r in results]:
                        results.append(VideoSearchResult(
                            url=video_url,
                            source='Archive.org',
                            title=title,
                            duration=duration
                        ))
                        
                except Exception:
                    continue
                    
        except Exception:
            pass
            
        return results[:num_results]


class PeerTubeSearchEngine(BaseVideoSearchEngine):
    """Motor de búsqueda de PeerTube (instancias públicas)"""
    
    INSTANCES = [
        'https://peertube.tv',
        'https://peertube.cpy.re',
        'https://video.ploud.fr',
    ]
    
    def search(self, keywords, num_results=20):
        """Busca videos en PeerTube"""
        results = []
        
        for instance in self.INSTANCES:
            if len(results) >= num_results:
                break
                
            try:
                url = f"{instance}/api/v1/search/videos?search={quote_plus(keywords)}&count={num_results}"
                
                response = self.session.get(url, timeout=15)
                
                if response.status_code != 200:
                    continue
                    
                data = response.json()
                
                for item in data.get('data', []):
                    try:
                        video_uuid = item.get('uuid')
                        title = item.get('name', 'Unknown')
                        duration = item.get('duration')
                        thumbnail = item.get('thumbnailPath')
                        
                        if thumbnail and not thumbnail.startswith('http'):
                            thumbnail = instance + thumbnail
                            
                        video_url = f"{instance}/videos/watch/{video_uuid}"
                        
                        if video_url not in [r.url for r in results]:
                            results.append(VideoSearchResult(
                                url=video_url,
                                source='PeerTube',
                                title=title,
                                duration=duration,
                                thumbnail=thumbnail
                            ))
                            
                    except Exception:
                        continue
                        
            except Exception:
                continue
                
        return results[:num_results]


class BingVideoSearchEngine(BaseVideoSearchEngine):
    """Motor de búsqueda de videos de Bing"""
    
    def search(self, keywords, num_results=20):
        """Busca videos en Bing"""
        results = []
        
        try:
            offset = 0
            attempts = 0
            max_attempts = (num_results // 10) + 2
            
            while len(results) < num_results and attempts < max_attempts:
                url = f"https://www.bing.com/videos/search?q={quote_plus(keywords)}&first={offset}"
                
                response = self.session.get(url, timeout=15)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Buscar videos en la página
                for item in soup.find_all('div', class_=re.compile('mc_vtvc')):
                    try:
                        # Extraer título
                        title_elem = item.find(['a', 'div'], class_=re.compile('title'))
                        title = title_elem.get_text(strip=True) if title_elem else 'Unknown'
                        
                        # Extraer URL
                        link = item.find('a', href=True)
                        if link:
                            href = link['href']
                            if href.startswith('/'):
                                href = 'https://www.bing.com' + href
                                
                            # Extraer URL real si es un redirect
                            if 'ru=' in href:
                                match = re.search(r'ru=([^&]+)', href)
                                if match:
                                    href = urllib.parse.unquote(match.group(1))
                                    
                            if href not in [r.url for r in results]:
                                results.append(VideoSearchResult(
                                    url=href,
                                    source='Bing Videos',
                                    title=title
                                ))
                                
                    except Exception:
                        continue
                        
                # Buscar en scripts
                scripts = soup.find_all('script')
                for script in scripts:
                    if script.string:
                        # Buscar URLs de videos
                        matches = re.findall(r'"contentUrl":"(https?://[^"]+\.(?:mp4|webm|mkv|avi|mov))"', script.string, re.IGNORECASE)
                        for match in matches:
                            if match not in [r.url for r in results]:
                                results.append(VideoSearchResult(
                                    url=match,
                                    source='Bing Videos',
                                    title=f"Video_{len(results)}"
                                ))
                                
                offset += 10
                attempts += 1
                time.sleep(0.5)
                
        except Exception:
            pass
            
        return results[:num_results]


# Diccionario de motores disponibles
VIDEO_SEARCH_ENGINES = {
    'YouTube': YouTubeSearchEngine,
    'Vimeo': VimeoSearchEngine,
    'Dailymotion': DailymotionSearchEngine,
    'Archive.org': ArchiveOrgSearchEngine,
    'PeerTube': PeerTubeSearchEngine,
    'Bing Videos': BingVideoSearchEngine,
}


def get_all_video_engines():
    """Retorna una instancia de cada motor de búsqueda de video"""
    return {name: engine_class() for name, engine_class in VIDEO_SEARCH_ENGINES.items()}


# Formatos de video soportados
VIDEO_FORMATS = {
    'mp4': 'MP4 (MPEG-4)',
    'webm': 'WebM',
    'mkv': 'MKV (Matroska)',
    'avi': 'AVI',
    'mov': 'MOV (QuickTime)',
    'flv': 'FLV (Flash Video)',
    'wmv': 'WMV (Windows Media)',
}
