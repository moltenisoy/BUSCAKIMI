#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image Downloader - Módulos de Búsqueda
Implementa búsquedas en múltiples motores: Google, Bing, Yandex, Brave, DuckDuckGo, Startpage
"""

import requests
import time
import re
import json
import urllib.parse
from bs4 import BeautifulSoup
from urllib.parse import quote_plus, urlparse, parse_qs, unquote


class SearchResult:
    """Clase para normalizar resultados de búsqueda"""
    def __init__(self, url, source, width=None, height=None, title=None):
        self.url = url
        self.source = source
        self.width = width
        self.height = height
        self.title = title
        
    def __repr__(self):
        return f"SearchResult(url={self.url[:50]}..., source={self.source})"


class BaseSearchEngine:
    """Clase base para motores de búsqueda"""
    NON_IMAGE_EXT_RE = re.compile(r'\.(ico)(?:$|\?)')
    REDIRECT_PARAM_CANDIDATES = (
        'imgurl', 'mediaurl', 'media_url', 'url', 'u', 'rurl', 'ru', 'image', 'img'
    )
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
        })
        
    def search(self, keywords, num_results=50):
        """Método a implementar en cada motor"""
        raise NotImplementedError

    def _request(self, method, url, **kwargs):
        """Request con reintentos y backoff para fallos comunes de red/bloqueo"""
        retries = kwargs.pop('retries', 3)
        retry_delay = kwargs.pop('retry_delay', 0.7)
        last_response = None

        for attempt in range(retries):
            try:
                response = self.session.request(method=method, url=url, **kwargs)
                last_response = response
                if response.status_code in (429, 500, 502, 503, 504):
                    if attempt < retries - 1:
                        time.sleep(retry_delay * (attempt + 1))
                        continue
                return response
            except requests.RequestException:
                if attempt < retries - 1:
                    time.sleep(retry_delay * (attempt + 1))
                    continue
        return last_response
        
    def _extract_image_info(self, url):
        """Extrae información de la imagen desde la URL"""
        width, height = None, None
        
        patterns = [
            r'/(\d+)x(\d+)/',
            r'-(\d+)x(\d+)',
            r'_(\d+)x(\d+)',
            r'\?(?:.*&)?w=(\d+)(?:&h=(\d+))?',
            r'\?(?:.*&)?width=(\d+)(?:&height=(\d+))?',
            r'/(\d+)_(\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                try:
                    width = int(match.group(1))
                    height = int(match.group(2)) if match.group(2) else None
                    break
                except (ValueError, IndexError):
                    pass
                    
        return width, height
        
    def _normalize_image_url(self, url):
        """Normaliza URLs de imagen (incluye extracción desde parámetros de redirección)"""
        if not url:
            return None

        if url.startswith('//'):
            url = 'https:' + url

        if not url.startswith('http'):
            return None

        parsed = urlparse(url)
        query = parse_qs(parsed.query)

        # La prioridad está dada por el orden del tuple (de más común a menos común).
        for key in self.REDIRECT_PARAM_CANDIDATES:
            value = query.get(key)
            if value:
                candidate = unquote(value[0])
                parsed_candidate = urlparse(candidate)
                if parsed_candidate.scheme in ('http', 'https'):
                    return candidate

        return url

    def _is_valid_image_url(self, url):
        """Verifica si la URL parece ser una imagen válida"""
        normalized = self._normalize_image_url(url)
        if not normalized:
            return False

        # Evitar URLs de tracking y ad-serving
        blocked_domains = [
            'doubleclick.net', 'googleadservices.com',
            'facebook.com', 'fbcdn.net',
            'adservice.google', 'adnxs.com',
        ]

        url_lower = normalized.lower()
        for domain in blocked_domains:
            if domain in url_lower:
                return False

        if self.NON_IMAGE_EXT_RE.search(url_lower):
            return False

        return True

    def _build_result(self, url, source, width=None, height=None, title=None):
        """Construye un SearchResult normalizado o None si la URL no es utilizable"""
        normalized = self._normalize_image_url(url)
        if not self._is_valid_image_url(normalized):
            return None
        return SearchResult(normalized, source, width, height, title)

    def _append_unique(self, results, seen, result):
        """Añade resultado único por URL"""
        if not result:
            return
        if result.url in seen:
            return
        seen.add(result.url)
        results.append(result)


class GoogleSearchEngine(BaseSearchEngine):
    """Motor de búsqueda de Google Images"""
    
    def search(self, keywords, num_results=50):
        """Busca imágenes en Google"""
        results = []
        seen = set()
        
        try:
            query = quote_plus(keywords)
            
            # Múltiples intentos con diferentes estrategias
            strategies = [
                lambda: self._search_google_scrape(query, num_results),
                lambda: self._search_google_ajax(query, num_results),
            ]
            
            for strategy in strategies:
                try:
                    if self.should_stop():
                        break
                    new_results = strategy()
                    if new_results:
                        for r in new_results:
                            self._append_unique(results, seen, r)
                        if len(results) >= num_results:
                            break
                except Exception:
                    continue
                    
        except Exception:
            pass
            
        return results[:num_results]
        
    def should_stop(self):
        """Verifica si se debe detener (sobrescribir si es necesario)"""
        return False
        
    def _search_google_scrape(self, query, num_results):
        """Scrapea la página de resultados de Google"""
        results = []
        seen = set()
        
        try:
            url = f"https://www.google.com/search?q={query}&tbm=isch&hl=en&safe=off"
            response = self._request('GET', url, timeout=15)
            
            if not response or response.status_code != 200:
                return results
                
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Buscar en scripts (Google guarda datos en JSON)
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string:
                    # Buscar URLs de imágenes
                    patterns = [
                        r'"(https?://[^"]+\.(?:jpg|jpeg|png|gif|webp|bmp)[^"]*)"',
                        r'"ou":"(https?://[^"]+)"',
                        r'"u":"(https?://[^"]+)"',
                    ]
                    for pattern in patterns:
                        matches = re.findall(pattern, script.string, re.IGNORECASE)
                        for match in matches:
                            width, height = self._extract_image_info(match)
                            result = self._build_result(match, 'Google', width, height)
                            self._append_unique(results, seen, result)
                                
            # Buscar en imágenes
            for img in soup.find_all('img'):
                src = img.get('data-src') or img.get('src')
                if src:
                    width = img.get('width')
                    height = img.get('height')
                    try:
                        width = int(width) if width else None
                        height = int(height) if height else None
                    except:
                        width, height = None, None
                    result = self._build_result(src, 'Google', width, height)
                    self._append_unique(results, seen, result)
                    
        except Exception:
            pass
            
        return results
        
    def _search_google_ajax(self, query, num_results):
        """Intenta buscar usando técnicas alternativas"""
        results = []
        seen = set()
        
        try:
            url = f"https://www.google.com/search?q={query}&tbm=isch&tbs=imgo:1&safe=off"
            response = self._request('GET', url, timeout=15)
            
            if not response or response.status_code != 200:
                return results
                
            # Buscar URLs en el HTML
            matches = re.findall(r'(https?://[^\s<>"\']+\.(?:jpg|jpeg|png|gif|webp|bmp))', 
                                response.text, re.IGNORECASE)
            for match in matches:
                width, height = self._extract_image_info(match)
                result = self._build_result(match, 'Google', width, height)
                self._append_unique(results, seen, result)
                    
        except Exception:
            pass
            
        return results


class BingSearchEngine(BaseSearchEngine):
    """Motor de búsqueda de Bing Images"""
    
    def search(self, keywords, num_results=50):
        """Busca imágenes en Bing"""
        results = []
        seen = set()
        
        try:
            query = quote_plus(keywords)
            
            offset = 0
            while len(results) < num_results and offset < num_results * 3:
                try:
                    url = f"https://www.bing.com/images/search?q={query}&first={offset}&adlt=off"
                    
                    response = self._request('GET', url, timeout=15)
                    
                    if not response or response.status_code != 200:
                        break
                        
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Buscar imágenes
                    for img in soup.find_all('img'):
                        src = img.get('src') or img.get('data-src')
                        if src:
                            if src.startswith('//'):
                                src = 'https:' + src
                            elif src.startswith('/'):
                                src = 'https://www.bing.com' + src
                                
                            width = img.get('width')
                            height = img.get('height')
                            try:
                                width = int(width) if width else None
                                height = int(height) if height else None
                            except:
                                width, height = None, None
                            result = self._build_result(src, 'Bing', width, height)
                            self._append_unique(results, seen, result)
                                    
                    # Buscar en murl (meta URL)
                    murl_pattern = re.compile(r'murl":"(https?://[^"]+)"')
                    matches = murl_pattern.findall(response.text)
                    for match in matches:
                        width, height = self._extract_image_info(match)
                        result = self._build_result(match, 'Bing', width, height)
                        self._append_unique(results, seen, result)
                            
                    offset += 35
                    time.sleep(0.3)
                    
                except Exception:
                    break
                    
        except Exception:
            pass
            
        return results[:num_results]


class YandexSearchEngine(BaseSearchEngine):
    """Motor de búsqueda de Yandex Images"""
    
    def search(self, keywords, num_results=50):
        """Busca imágenes en Yandex"""
        results = []
        seen = set()
        
        try:
            query = quote_plus(keywords)
            
            # Visitar página principal primero
            try:
                self._request('GET', 'https://yandex.com/images/', timeout=10)
            except:
                pass
                
            pages = 0
            max_pages = (num_results // 30) + 2
            
            while len(results) < num_results and pages < max_pages:
                try:
                    url = f"https://yandex.com/images/search?text={query}&p={pages}&family=no"
                    
                    response = self._request('GET', url, timeout=15)
                    
                    if not response or response.status_code != 200:
                        break
                        
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Buscar en scripts
                    scripts = soup.find_all('script')
                    for script in scripts:
                        if script.string:
                            matches = re.findall(
                                r'"url":"(https?://[^"]+\.(?:jpg|jpeg|png|gif|webp|bmp))"',
                                script.string, re.IGNORECASE
                            )
                            for match in matches:
                                width, height = self._extract_image_info(match)
                                result = self._build_result(match, 'Yandex', width, height)
                                self._append_unique(results, seen, result)
                                    
                    # Buscar imágenes
                    for img in soup.find_all('img'):
                        src = img.get('src') or img.get('data-src')
                        if src:
                            if src.startswith('//'):
                                src = 'https:' + src
                            elif src.startswith('/'):
                                src = 'https://yandex.com' + src
                                
                            width, height = self._extract_image_info(src)
                            result = self._build_result(src, 'Yandex', width, height)
                            self._append_unique(results, seen, result)
                                
                    pages += 1
                    time.sleep(0.3)
                    
                except Exception:
                    break
                    
        except Exception:
            pass
            
        return results[:num_results]


class DuckDuckGoSearchEngine(BaseSearchEngine):
    """Motor de búsqueda de DuckDuckGo Images"""
    
    def search(self, keywords, num_results=50):
        """Busca imágenes en DuckDuckGo"""
        results = []
        seen = set()
        
        try:
            # Obtener token
            token = self._get_ddg_token(keywords)
            
            if not token:
                return results
                
            offset = 0
            while len(results) < num_results and offset < num_results * 2:
                try:
                    url = f"https://duckduckgo.com/i.js?q={quote_plus(keywords)}&o=json&s={offset}&vqd={token}&kp=-2"
                    
                    response = self._request('GET', url, timeout=15)
                    
                    if not response or response.status_code != 200:
                        break
                        
                    data = response.json()
                    
                    if 'results' in data:
                        for item in data['results']:
                            image_url = item.get('image')
                            if image_url:
                                width = item.get('width')
                                height = item.get('height')
                                title = item.get('title')
                                result = self._build_result(image_url, 'DuckDuckGo', width, height, title)
                                self._append_unique(results, seen, result)
                                    
                    if len(data.get('results', [])) == 0:
                        break
                        
                    offset += 50
                    time.sleep(0.3)
                    
                except Exception:
                    break
                    
        except Exception:
            pass
            
        return results[:num_results]
        
    def _get_ddg_token(self, keywords):
        """Obtiene el token de DuckDuckGo"""
        try:
            url = f"https://duckduckgo.com/?q={quote_plus(keywords)}&iax=images&ia=images"
            response = self._request('GET', url, timeout=15)
            if not response:
                return None
            
            match = re.search(r'vqd=([\d-]+)', response.text)
            if match:
                return match.group(1)
                
            match = re.search(r'"vqd":"([^"]+)"', response.text)
            if match:
                return match.group(1)
                
        except Exception:
            pass
            
        return None


class BraveSearchEngine(BaseSearchEngine):
    """Motor de búsqueda de Brave Images"""
    
    def search(self, keywords, num_results=50):
        """Busca imágenes en Brave"""
        results = []
        seen = set()
        
        try:
            query = quote_plus(keywords)
            
            offset = 0
            attempts = 0
            max_attempts = 10
            
            while len(results) < num_results and attempts < max_attempts:
                try:
                    url = f"https://search.brave.com/images?q={query}&offset={offset}&safesearch=off"
                    
                    response = self._request('GET', url, timeout=15)
                    
                    if not response or response.status_code != 200:
                        break
                        
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Buscar imágenes
                    for img in soup.find_all('img'):
                        src = img.get('src') or img.get('data-src')
                        if src:
                            width = img.get('width')
                            height = img.get('height')
                            try:
                                width = int(width) if width else None
                                height = int(height) if height else None
                            except:
                                width, height = None, None
                            result = self._build_result(src, 'Brave', width, height)
                            self._append_unique(results, seen, result)
                                
                    # Buscar en scripts
                    scripts = soup.find_all('script')
                    for script in scripts:
                        if script.string:
                            matches = re.findall(
                                r'"(https?://[^"]+\.(?:jpg|jpeg|png|gif|webp|bmp))"',
                                script.string, re.IGNORECASE
                            )
                            for match in matches:
                                width, height = self._extract_image_info(match)
                                result = self._build_result(match, 'Brave', width, height)
                                self._append_unique(results, seen, result)
                                    
                    offset += 50
                    attempts += 1
                    time.sleep(0.3)
                    
                except Exception:
                    break
                    
        except Exception:
            pass
            
        return results[:num_results]


class StartpageSearchEngine(BaseSearchEngine):
    """Motor de búsqueda de Startpage Images"""
    
    def search(self, keywords, num_results=50):
        """Busca imágenes en Startpage"""
        results = []
        seen = set()
        
        try:
            query = quote_plus(keywords)
            
            offset = 0
            attempts = 0
            max_attempts = 5
            
            while len(results) < num_results and attempts < max_attempts:
                try:
                    # Obtener cookies primero
                    try:
                        self._request('GET', 'https://www.startpage.com/', timeout=10)
                    except:
                        pass
                        
                    search_url = "https://www.startpage.com/do/search"
                    data = {
                        'query': keywords,
                        'cat': 'pics',
                        'pl': 'opensearch',
                        'offset': offset,
                        'safeSearch': 'off'
                    }
                    
                    headers = {
                        'Referer': 'https://www.startpage.com/',
                        'Content-Type': 'application/x-www-form-urlencoded'
                    }
                    
                    response = self._request('POST', search_url, data=data, headers=headers, timeout=15)
                    
                    if not response or response.status_code != 200:
                        break
                        
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Buscar imágenes
                    for img in soup.find_all('img'):
                        src = img.get('src') or img.get('data-src')
                        if src:
                            if src.startswith('//'):
                                src = 'https:' + src
                            elif src.startswith('/'):
                                src = 'https://www.startpage.com' + src
                                
                            width = img.get('width')
                            height = img.get('height')
                            try:
                                width = int(width) if width else None
                                height = int(height) if height else None
                            except:
                                width, height = None, None
                            result = self._build_result(src, 'Startpage', width, height)
                            self._append_unique(results, seen, result)
                                
                    # Buscar URLs en links externos
                    for a in soup.find_all('a', href=True):
                        href = a['href']
                        if 'external_link' in href or 'proxy' in href:
                            match = re.search(r'u=([^&]+)', href)
                            if match:
                                real_url = urllib.parse.unquote(match.group(1))
                                width, height = self._extract_image_info(real_url)
                                result = self._build_result(real_url, 'Startpage', width, height)
                                self._append_unique(results, seen, result)
                                    
                    offset += 20
                    attempts += 1
                    time.sleep(0.3)
                    
                except Exception:
                    attempts += 1
                    time.sleep(0.5)
                    
        except Exception:
            pass
            
        return results[:num_results]


# Diccionario de motores disponibles
SEARCH_ENGINES = {
    'Google': GoogleSearchEngine,
    'Bing': BingSearchEngine,
    'Yandex': YandexSearchEngine,
    'DuckDuckGo': DuckDuckGoSearchEngine,
    'Brave': BraveSearchEngine,
    'Startpage': StartpageSearchEngine,
}


def get_all_engines():
    """Retorna una instancia de cada motor de búsqueda"""
    return {name: engine_class() for name, engine_class in SEARCH_ENGINES.items()}
