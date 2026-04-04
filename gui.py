#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image & Video Downloader Pro - Interfaz Gráfica
Ventana principal con pestañas para imágenes y videos
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import os
import sys

# Asegurar importación correcta
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

from downloader import ImageDownloader
from video_downloader import VideoDownloader
from utils import validate_positive_int, validate_positive_float


class ImageDownloaderGUI:
    """Interfaz gráfica principal del descargador"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Image & Video Downloader Pro")
        self.root.geometry("750x850")
        self.root.minsize(700, 800)
        
        # Centrar ventana
        self.center_window()
        
        # Estado
        self.is_running = False
        self.downloader = None
        self.download_thread = None
        
        # Crear notebook (pestañas)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Pestaña de Imágenes
        self.images_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.images_frame, text="  📷 Imágenes  ")
        
        # Pestaña de Videos
        self.videos_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.videos_frame, text="  🎬 Videos  ")
        
        # Configurar estilos
        self.setup_styles()
        
        # Inicializar pestañas
        self.init_images_tab()
        self.init_videos_tab()
        
    def center_window(self):
        """Centra la ventana en la pantalla"""
        self.root.update_idletasks()
        width = 750
        height = 850
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        
    def setup_styles(self):
        """Configura los estilos de la interfaz"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Estilo para botones
        style.configure('Primary.TButton', 
                       font=('Segoe UI', 11, 'bold'),
                       foreground='white',
                       background='#2196F3')
        
        style.configure('Danger.TButton',
                       font=('Segoe UI', 11, 'bold'),
                       foreground='white', 
                       background='#f44336')
        
        # Estilo para frames
        style.configure('Card.TLabelframe', background='#ffffff')
        style.configure('Card.TLabelframe.Label', 
                       font=('Segoe UI', 10, 'bold'),
                       foreground='#333333')
        
        # Estilo para notebook
        style.configure('TNotebook', tabmargins=[2, 5, 2, 0])
        style.configure('TNotebook.Tab', font=('Segoe UI', 11, 'bold'), padding=[15, 8])
        
    # =========================================================================
    # PESTAÑA DE IMÁGENES
    # =========================================================================
    def init_images_tab(self):
        """Inicializa la pestaña de imágenes"""
        frame = self.images_frame
        frame.columnconfigure(0, weight=1)
        
        # Variables de control para imágenes
        self.img_keywords = tk.StringVar()
        self.img_min_images = tk.IntVar(value=50)
        
        # Filtros de formato
        self.img_filter_jpg = tk.BooleanVar(value=True)
        self.img_filter_png = tk.BooleanVar(value=True)
        self.img_filter_gif = tk.BooleanVar(value=False)
        self.img_filter_webp = tk.BooleanVar(value=True)
        self.img_filter_bmp = tk.BooleanVar(value=False)
        
        # Filtros de dimensiones
        self.img_use_min_width = tk.BooleanVar(value=False)
        self.img_use_max_width = tk.BooleanVar(value=False)
        self.img_use_min_height = tk.BooleanVar(value=False)
        self.img_use_max_height = tk.BooleanVar(value=False)
        self.img_min_width = tk.IntVar(value=800)
        self.img_max_width = tk.IntVar(value=4000)
        self.img_min_height = tk.IntVar(value=600)
        self.img_max_height = tk.IntVar(value=3000)
        
        # Filtros de tamaño de archivo
        self.img_use_min_size = tk.BooleanVar(value=False)
        self.img_use_max_size = tk.BooleanVar(value=False)
        self.img_min_size = tk.DoubleVar(value=50)  # KB
        self.img_max_size = tk.DoubleVar(value=5000)  # KB
        
        # Título
        title_label = ttk.Label(
            frame, 
            text="Descargador de Imágenes",
            font=('Segoe UI', 16, 'bold'),
            foreground='#1976D2'
        )
        title_label.grid(row=0, column=0, pady=(10, 5), sticky=tk.W, padx=10)
        
        subtitle_label = ttk.Label(
            frame,
            text="Busca y descarga imágenes desde Google, Bing, Yandex, DuckDuckGo, Brave y Startpage",
            font=('Segoe UI', 9),
            foreground='#666666'
        )
        subtitle_label.grid(row=1, column=0, pady=(0, 15), sticky=tk.W, padx=10)
        
        # Canvas con scrollbar para contenido
        canvas = tk.Canvas(frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw", width=700)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Bind mousewheel
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        canvas.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=10)
        scrollbar.grid(row=2, column=1, sticky=(tk.N, tk.S))
        frame.rowconfigure(2, weight=1)
        
        scrollable_frame.columnconfigure(0, weight=1)
        
        row = 0
        
        # === SECCIÓN: Búsqueda ===
        keyword_frame = ttk.LabelFrame(scrollable_frame, text="Búsqueda", padding="15")
        keyword_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        keyword_frame.columnconfigure(0, weight=1)
        
        ttk.Label(keyword_frame, text="Palabras clave:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        self.img_keyword_entry = ttk.Entry(keyword_frame, textvariable=self.img_keywords, font=('Segoe UI', 10))
        self.img_keyword_entry.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(keyword_frame, text="Mínimo de imágenes:").grid(row=2, column=0, sticky=tk.W, pady=(0, 5))
        ttk.Spinbox(keyword_frame, from_=1, to=1000, textvariable=self.img_min_images, width=10).grid(row=3, column=0, sticky=tk.W)
        
        row += 1
        
        # === SECCIÓN: Filtros de formato ===
        format_frame = ttk.LabelFrame(scrollable_frame, text="Formatos de imagen", padding="15")
        format_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        
        ttk.Checkbutton(format_frame, text="JPG/JPEG", variable=self.img_filter_jpg).grid(row=0, column=0, sticky=tk.W, padx=(0, 20))
        ttk.Checkbutton(format_frame, text="PNG", variable=self.img_filter_png).grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        ttk.Checkbutton(format_frame, text="GIF", variable=self.img_filter_gif).grid(row=0, column=2, sticky=tk.W, padx=(0, 20))
        ttk.Checkbutton(format_frame, text="WebP", variable=self.img_filter_webp).grid(row=1, column=0, sticky=tk.W, padx=(0, 20), pady=(5, 0))
        ttk.Checkbutton(format_frame, text="BMP", variable=self.img_filter_bmp).grid(row=1, column=1, sticky=tk.W, padx=(0, 20), pady=(5, 0))
        
        row += 1
        
        # === SECCIÓN: Filtros de dimensiones ===
        dim_frame = ttk.LabelFrame(scrollable_frame, text="Dimensiones (píxeles)", padding="15")
        dim_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        
        ttk.Checkbutton(dim_frame, text="Ancho mín:", variable=self.img_use_min_width).grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(dim_frame, textvariable=self.img_min_width, width=8).grid(row=0, column=1, sticky=tk.W, padx=(5, 15))
        
        ttk.Checkbutton(dim_frame, text="Ancho máx:", variable=self.img_use_max_width).grid(row=0, column=2, sticky=tk.W)
        ttk.Entry(dim_frame, textvariable=self.img_max_width, width=8).grid(row=0, column=3, sticky=tk.W, padx=(5, 0))
        
        ttk.Checkbutton(dim_frame, text="Alto mín:", variable=self.img_use_min_height).grid(row=1, column=0, sticky=tk.W, pady=(10, 0))
        ttk.Entry(dim_frame, textvariable=self.img_min_height, width=8).grid(row=1, column=1, sticky=tk.W, padx=(5, 15), pady=(10, 0))
        
        ttk.Checkbutton(dim_frame, text="Alto máx:", variable=self.img_use_max_height).grid(row=1, column=2, sticky=tk.W, pady=(10, 0))
        ttk.Entry(dim_frame, textvariable=self.img_max_height, width=8).grid(row=1, column=3, sticky=tk.W, padx=(5, 0), pady=(10, 0))
        
        row += 1
        
        # === SECCIÓN: Filtros de tamaño ===
        size_frame = ttk.LabelFrame(scrollable_frame, text="Tamaño de archivo (KB)", padding="15")
        size_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        
        ttk.Checkbutton(size_frame, text="Mínimo:", variable=self.img_use_min_size).grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(size_frame, textvariable=self.img_min_size, width=10).grid(row=0, column=1, sticky=tk.W, padx=(5, 5))
        ttk.Label(size_frame, text="KB").grid(row=0, column=2, sticky=tk.W)
        
        ttk.Checkbutton(size_frame, text="Máximo:", variable=self.img_use_max_size).grid(row=0, column=3, sticky=tk.W, padx=(20, 0))
        ttk.Entry(size_frame, textvariable=self.img_max_size, width=10).grid(row=0, column=4, sticky=tk.W, padx=(5, 5))
        ttk.Label(size_frame, text="KB").grid(row=0, column=5, sticky=tk.W)
        
        row += 1
        
        # === SECCIÓN: Contador y botones ===
        control_frame = ttk.LabelFrame(scrollable_frame, text="Control", padding="15")
        control_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        control_frame.columnconfigure(0, weight=1)
        
        # Contador
        counter_frame = ttk.Frame(control_frame)
        counter_frame.grid(row=0, column=0, sticky=tk.W)
        
        self.img_counter_label = ttk.Label(
            counter_frame,
            text="Descargadas: 0 / 0",
            font=('Segoe UI', 14, 'bold'),
            foreground='#4CAF50'
        )
        self.img_counter_label.pack(anchor=tk.W)
        
        self.img_status_label = ttk.Label(
            counter_frame,
            text="Listo para iniciar",
            font=('Segoe UI', 9),
            foreground='#666666'
        )
        self.img_status_label.pack(anchor=tk.W, pady=(5, 0))
        
        # Botones
        button_frame = ttk.Frame(control_frame)
        button_frame.grid(row=0, column=1, sticky=tk.E)
        
        self.img_start_button = tk.Button(
            button_frame,
            text="▶  INICIAR",
            font=('Segoe UI', 12, 'bold'),
            bg='#4CAF50',
            fg='white',
            activebackground='#45a049',
            activeforeground='white',
            width=12,
            height=1,
            cursor='hand2',
            relief=tk.FLAT,
            command=self.start_image_download
        )
        self.img_start_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.img_stop_button = tk.Button(
            button_frame,
            text="⏹  DETENER",
            font=('Segoe UI', 12, 'bold'),
            bg='#f44336',
            fg='white',
            activebackground='#da190b',
            activeforeground='white',
            width=12,
            height=1,
            cursor='hand2',
            relief=tk.FLAT,
            command=self.stop_download,
            state=tk.DISABLED
        )
        self.img_stop_button.pack(side=tk.LEFT)
        
        row += 1
        
        # === SECCIÓN: Log ===
        log_frame = ttk.LabelFrame(scrollable_frame, text="Registro", padding="10")
        log_frame.grid(row=row, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10), padx=5)
        log_frame.columnconfigure(0, weight=1)
        
        self.img_log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            font=('Consolas', 9),
            height=10,
            state=tk.DISABLED
        )
        self.img_log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
    # =========================================================================
    # PESTAÑA DE VIDEOS
    # =========================================================================
    def init_videos_tab(self):
        """Inicializa la pestaña de videos"""
        frame = self.videos_frame
        frame.columnconfigure(0, weight=1)
        
        # Variables de control para videos
        self.vid_keywords = tk.StringVar()
        self.vid_min_videos = tk.IntVar(value=10)
        
        # Filtros de formato
        self.vid_filter_mp4 = tk.BooleanVar(value=True)
        self.vid_filter_webm = tk.BooleanVar(value=True)
        self.vid_filter_mkv = tk.BooleanVar(value=False)
        self.vid_filter_avi = tk.BooleanVar(value=False)
        self.vid_filter_mov = tk.BooleanVar(value=False)
        self.vid_filter_flv = tk.BooleanVar(value=False)
        self.vid_filter_wmv = tk.BooleanVar(value=False)
        
        # Filtros de duración
        self.vid_use_min_duration = tk.BooleanVar(value=False)
        self.vid_use_max_duration = tk.BooleanVar(value=False)
        self.vid_min_duration = tk.IntVar(value=60)  # segundos
        self.vid_max_duration = tk.IntVar(value=600)  # segundos
        
        # Filtros de tamaño
        self.vid_use_min_size = tk.BooleanVar(value=False)
        self.vid_use_max_size = tk.BooleanVar(value=False)
        self.vid_min_size = tk.DoubleVar(value=10)  # MB
        self.vid_max_size = tk.DoubleVar(value=500)  # MB
        
        # Título
        title_label = ttk.Label(
            frame, 
            text="Descargador de Videos",
            font=('Segoe UI', 16, 'bold'),
            foreground='#9C27B0'
        )
        title_label.grid(row=0, column=0, pady=(10, 5), sticky=tk.W, padx=10)
        
        subtitle_label = ttk.Label(
            frame,
            text="Busca y descarga videos desde YouTube, Vimeo, Dailymotion, Archive.org y más",
            font=('Segoe UI', 9),
            foreground='#666666'
        )
        subtitle_label.grid(row=1, column=0, pady=(0, 15), sticky=tk.W, padx=10)
        
        # Canvas con scrollbar
        canvas = tk.Canvas(frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw", width=700)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=10)
        scrollbar.grid(row=2, column=1, sticky=(tk.N, tk.S))
        frame.rowconfigure(2, weight=1)
        
        scrollable_frame.columnconfigure(0, weight=1)
        
        row = 0
        
        # === SECCIÓN: Búsqueda ===
        keyword_frame = ttk.LabelFrame(scrollable_frame, text="Búsqueda", padding="15")
        keyword_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        keyword_frame.columnconfigure(0, weight=1)
        
        ttk.Label(keyword_frame, text="Palabras clave:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        self.vid_keyword_entry = ttk.Entry(keyword_frame, textvariable=self.vid_keywords, font=('Segoe UI', 10))
        self.vid_keyword_entry.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(keyword_frame, text="Mínimo de videos:").grid(row=2, column=0, sticky=tk.W, pady=(0, 5))
        ttk.Spinbox(keyword_frame, from_=1, to=100, textvariable=self.vid_min_videos, width=10).grid(row=3, column=0, sticky=tk.W)
        
        row += 1
        
        # === SECCIÓN: Filtros de formato ===
        format_frame = ttk.LabelFrame(scrollable_frame, text="Formatos de video", padding="15")
        format_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        
        ttk.Checkbutton(format_frame, text="MP4", variable=self.vid_filter_mp4).grid(row=0, column=0, sticky=tk.W, padx=(0, 20))
        ttk.Checkbutton(format_frame, text="WebM", variable=self.vid_filter_webm).grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        ttk.Checkbutton(format_frame, text="MKV", variable=self.vid_filter_mkv).grid(row=0, column=2, sticky=tk.W, padx=(0, 20))
        ttk.Checkbutton(format_frame, text="AVI", variable=self.vid_filter_avi).grid(row=1, column=0, sticky=tk.W, padx=(0, 20), pady=(5, 0))
        ttk.Checkbutton(format_frame, text="MOV", variable=self.vid_filter_mov).grid(row=1, column=1, sticky=tk.W, padx=(0, 20), pady=(5, 0))
        ttk.Checkbutton(format_frame, text="FLV", variable=self.vid_filter_flv).grid(row=1, column=2, sticky=tk.W, padx=(0, 20), pady=(5, 0))
        ttk.Checkbutton(format_frame, text="WMV", variable=self.vid_filter_wmv).grid(row=2, column=0, sticky=tk.W, padx=(0, 20), pady=(5, 0))
        
        row += 1
        
        # === SECCIÓN: Filtros de duración ===
        dur_frame = ttk.LabelFrame(scrollable_frame, text="Duración (segundos)", padding="15")
        dur_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        
        ttk.Checkbutton(dur_frame, text="Mínima:", variable=self.vid_use_min_duration).grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(dur_frame, textvariable=self.vid_min_duration, width=10).grid(row=0, column=1, sticky=tk.W, padx=(5, 5))
        ttk.Label(dur_frame, text="seg").grid(row=0, column=2, sticky=tk.W)
        
        ttk.Checkbutton(dur_frame, text="Máxima:", variable=self.vid_use_max_duration).grid(row=0, column=3, sticky=tk.W, padx=(20, 0))
        ttk.Entry(dur_frame, textvariable=self.vid_max_duration, width=10).grid(row=0, column=4, sticky=tk.W, padx=(5, 5))
        ttk.Label(dur_frame, text="seg").grid(row=0, column=5, sticky=tk.W)
        
        row += 1
        
        # === SECCIÓN: Filtros de tamaño ===
        size_frame = ttk.LabelFrame(scrollable_frame, text="Tamaño de archivo (MB)", padding="15")
        size_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        
        ttk.Checkbutton(size_frame, text="Mínimo:", variable=self.vid_use_min_size).grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(size_frame, textvariable=self.vid_min_size, width=10).grid(row=0, column=1, sticky=tk.W, padx=(5, 5))
        ttk.Label(size_frame, text="MB").grid(row=0, column=2, sticky=tk.W)
        
        ttk.Checkbutton(size_frame, text="Máximo:", variable=self.vid_use_max_size).grid(row=0, column=3, sticky=tk.W, padx=(20, 0))
        ttk.Entry(size_frame, textvariable=self.vid_max_size, width=10).grid(row=0, column=4, sticky=tk.W, padx=(5, 5))
        ttk.Label(size_frame, text="MB").grid(row=0, column=5, sticky=tk.W)
        
        row += 1
        
        # Nota sobre yt-dlp
        note_frame = ttk.Frame(scrollable_frame)
        note_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        
        note_label = ttk.Label(
            note_frame,
            text="ℹ️ Nota: La descarga de videos requiere yt-dlp. Se instalará automáticamente.",
            font=('Segoe UI', 9, 'italic'),
            foreground='#666666'
        )
        note_label.pack(anchor=tk.W)
        
        row += 1
        
        # === SECCIÓN: Contador y botones ===
        control_frame = ttk.LabelFrame(scrollable_frame, text="Control", padding="15")
        control_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 10), padx=5)
        control_frame.columnconfigure(0, weight=1)
        
        # Contador
        counter_frame = ttk.Frame(control_frame)
        counter_frame.grid(row=0, column=0, sticky=tk.W)
        
        self.vid_counter_label = ttk.Label(
            counter_frame,
            text="Descargados: 0 / 0",
            font=('Segoe UI', 14, 'bold'),
            foreground='#9C27B0'
        )
        self.vid_counter_label.pack(anchor=tk.W)
        
        self.vid_status_label = ttk.Label(
            counter_frame,
            text="Listo para iniciar",
            font=('Segoe UI', 9),
            foreground='#666666'
        )
        self.vid_status_label.pack(anchor=tk.W, pady=(5, 0))
        
        # Botones
        button_frame = ttk.Frame(control_frame)
        button_frame.grid(row=0, column=1, sticky=tk.E)
        
        self.vid_start_button = tk.Button(
            button_frame,
            text="▶  INICIAR",
            font=('Segoe UI', 12, 'bold'),
            bg='#9C27B0',
            fg='white',
            activebackground='#7B1FA2',
            activeforeground='white',
            width=12,
            height=1,
            cursor='hand2',
            relief=tk.FLAT,
            command=self.start_video_download
        )
        self.vid_start_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.vid_stop_button = tk.Button(
            button_frame,
            text="⏹  DETENER",
            font=('Segoe UI', 12, 'bold'),
            bg='#f44336',
            fg='white',
            activebackground='#da190b',
            activeforeground='white',
            width=12,
            height=1,
            cursor='hand2',
            relief=tk.FLAT,
            command=self.stop_download,
            state=tk.DISABLED
        )
        self.vid_stop_button.pack(side=tk.LEFT)
        
        row += 1
        
        # === SECCIÓN: Log ===
        log_frame = ttk.LabelFrame(scrollable_frame, text="Registro", padding="10")
        log_frame.grid(row=row, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10), padx=5)
        log_frame.columnconfigure(0, weight=1)
        
        self.vid_log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            font=('Consolas', 9),
            height=10,
            state=tk.DISABLED
        )
        self.vid_log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
    # =========================================================================
    # MÉTODOS COMUNES
    # =========================================================================
    def log(self, message, level="INFO", is_video=False):
        """Añade un mensaje al log"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        
        colors = {
            "INFO": "#333333",
            "SUCCESS": "#4CAF50",
            "WARNING": "#FF9800",
            "ERROR": "#f44336",
            "ENGINE": "#2196F3"
        }
        
        log_widget = self.vid_log_text if is_video else self.img_log_text
        
        log_widget.configure(state=tk.NORMAL)
        log_widget.insert(tk.END, f"[{timestamp}] ", "timestamp")
        log_widget.insert(tk.END, f"{message}\n", level)
        
        # Configurar tags de color
        log_widget.tag_config("timestamp", foreground="#666666")
        log_widget.tag_config("INFO", foreground=colors["INFO"])
        log_widget.tag_config("SUCCESS", foreground=colors["SUCCESS"])
        log_widget.tag_config("WARNING", foreground=colors["WARNING"])
        log_widget.tag_config("ERROR", foreground=colors["ERROR"])
        log_widget.tag_config("ENGINE", foreground=colors["ENGINE"])
        
        log_widget.see(tk.END)
        log_widget.configure(state=tk.DISABLED)
        
    def update_counter(self, downloaded, total, is_video=False):
        """Actualiza el contador de descargas"""
        if is_video:
            self.vid_counter_label.config(text=f"Descargados: {downloaded} / {total}")
        else:
            self.img_counter_label.config(text=f"Descargadas: {downloaded} / {total}")
        
    def update_status(self, message, is_video=False):
        """Actualiza el estado mostrado"""
        if is_video:
            self.vid_status_label.config(text=message)
        else:
            self.img_status_label.config(text=message)
            
    # =========================================================================
    # IMÁGENES - Métodos específicos
    # =========================================================================
    def get_image_filters(self):
        """Obtiene los filtros configurados para imágenes"""
        formats = []
        if self.img_filter_jpg.get():
            formats.extend(['jpg', 'jpeg'])
        if self.img_filter_png.get():
            formats.append('png')
        if self.img_filter_gif.get():
            formats.append('gif')
        if self.img_filter_webp.get():
            formats.append('webp')
        if self.img_filter_bmp.get():
            formats.append('bmp')
            
        filters = {
            'formats': formats if formats else None,
            'min_width': self.img_min_width.get() if self.img_use_min_width.get() else None,
            'max_width': self.img_max_width.get() if self.img_use_max_width.get() else None,
            'min_height': self.img_min_height.get() if self.img_use_min_height.get() else None,
            'max_height': self.img_max_height.get() if self.img_use_max_height.get() else None,
            'min_size_kb': self.img_min_size.get() if self.img_use_min_size.get() else None,
            'max_size_kb': self.img_max_size.get() if self.img_use_max_size.get() else None,
        }
        
        return filters
        
    def validate_image_inputs(self):
        """Valida los inputs del usuario para imágenes"""
        keywords = self.img_keywords.get().strip()
        if not keywords:
            messagebox.showerror("Error", "Por favor ingresa al menos una palabra clave.")
            return False
            
        min_img = self.img_min_images.get()
        if min_img < 1:
            messagebox.showerror("Error", "El número mínimo de imágenes debe ser al menos 1.")
            return False
            
        return True
        
    def start_image_download(self):
        """Inicia el proceso de descarga de imágenes"""
        if not self.validate_image_inputs():
            return
            
        self.is_running = True
        self.set_buttons_state(True, is_video=False)
        self.img_keyword_entry.config(state=tk.DISABLED)
        
        # Limpiar log
        self.img_log_text.configure(state=tk.NORMAL)
        self.img_log_text.delete(1.0, tk.END)
        self.img_log_text.configure(state=tk.DISABLED)
        
        keywords = self.img_keywords.get().strip()
        min_images = self.img_min_images.get()
        filters = self.get_image_filters()
        
        self.log(f"Iniciando búsqueda para: '{keywords}'", "INFO")
        self.log(f"Objetivo: {min_images} imágenes", "INFO")
        self.log(f"Filtros activos: {filters}", "INFO")
        
        # Crear downloader
        self.downloader = ImageDownloader(
            keywords=keywords,
            min_images=min_images,
            filters=filters,
            log_callback=lambda m, l: self.log(m, l, is_video=False),
            counter_callback=lambda d, t: self.update_counter(d, t, is_video=False),
            status_callback=lambda m: self.update_status(m, is_video=False),
            stop_check=lambda: not self.is_running
        )
        
        # Iniciar en thread separado
        self.download_thread = threading.Thread(target=self.image_download_worker, daemon=True)
        self.download_thread.start()
        
    def image_download_worker(self):
        """Worker thread para la descarga de imágenes"""
        try:
            self.downloader.download_all()
        except Exception as e:
            self.log(f"Error en la descarga: {str(e)}", "ERROR", is_video=False)
        finally:
            self.root.after(0, lambda: self.download_finished(is_video=False))
            
    # =========================================================================
    # VIDEOS - Métodos específicos
    # =========================================================================
    def get_video_filters(self):
        """Obtiene los filtros configurados para videos"""
        formats = []
        if self.vid_filter_mp4.get():
            formats.append('mp4')
        if self.vid_filter_webm.get():
            formats.append('webm')
        if self.vid_filter_mkv.get():
            formats.append('mkv')
        if self.vid_filter_avi.get():
            formats.append('avi')
        if self.vid_filter_mov.get():
            formats.append('mov')
        if self.vid_filter_flv.get():
            formats.append('flv')
        if self.vid_filter_wmv.get():
            formats.append('wmv')
            
        filters = {
            'formats': formats if formats else None,
            'min_duration': self.vid_min_duration.get() if self.vid_use_min_duration.get() else None,
            'max_duration': self.vid_max_duration.get() if self.vid_use_max_duration.get() else None,
            'min_size_mb': self.vid_min_size.get() if self.vid_use_min_size.get() else None,
            'max_size_mb': self.vid_max_size.get() if self.vid_use_max_size.get() else None,
        }
        
        return filters
        
    def validate_video_inputs(self):
        """Valida los inputs del usuario para videos"""
        keywords = self.vid_keywords.get().strip()
        if not keywords:
            messagebox.showerror("Error", "Por favor ingresa al menos una palabra clave.")
            return False
            
        min_vid = self.vid_min_videos.get()
        if min_vid < 1:
            messagebox.showerror("Error", "El número mínimo de videos debe ser al menos 1.")
            return False
            
        return True
        
    def start_video_download(self):
        """Inicia el proceso de descarga de videos"""
        if not self.validate_video_inputs():
            return
            
        self.is_running = True
        self.set_buttons_state(True, is_video=True)
        self.vid_keyword_entry.config(state=tk.DISABLED)
        
        # Limpiar log
        self.vid_log_text.configure(state=tk.NORMAL)
        self.vid_log_text.delete(1.0, tk.END)
        self.vid_log_text.configure(state=tk.DISABLED)
        
        keywords = self.vid_keywords.get().strip()
        min_videos = self.vid_min_videos.get()
        filters = self.get_video_filters()
        
        self.log(f"Iniciando búsqueda de videos para: '{keywords}'", "INFO", is_video=True)
        self.log(f"Objetivo: {min_videos} videos", "INFO", is_video=True)
        self.log(f"Filtros activos: {filters}", "INFO", is_video=True)
        
        # Crear downloader
        self.downloader = VideoDownloader(
            keywords=keywords,
            min_videos=min_videos,
            filters=filters,
            log_callback=lambda m, l: self.log(m, l, is_video=True),
            counter_callback=lambda d, t: self.update_counter(d, t, is_video=True),
            status_callback=lambda m: self.update_status(m, is_video=True),
            stop_check=lambda: not self.is_running
        )
        
        # Iniciar en thread separado
        self.download_thread = threading.Thread(target=self.video_download_worker, daemon=True)
        self.download_thread.start()
        
    def video_download_worker(self):
        """Worker thread para la descarga de videos"""
        try:
            self.downloader.download_all()
        except Exception as e:
            self.log(f"Error en la descarga: {str(e)}", "ERROR", is_video=True)
        finally:
            self.root.after(0, lambda: self.download_finished(is_video=True))
            
    # =========================================================================
    # MÉTODOS COMUNES DE CONTROL
    # =========================================================================
    def set_buttons_state(self, running, is_video):
        """Establece el estado de los botones"""
        if is_video:
            self.vid_start_button.config(state=tk.DISABLED if running else tk.NORMAL)
            self.vid_stop_button.config(state=tk.NORMAL if running else tk.DISABLED)
        else:
            self.img_start_button.config(state=tk.DISABLED if running else tk.NORMAL)
            self.img_stop_button.config(state=tk.NORMAL if running else tk.DISABLED)
            
    def download_finished(self, is_video):
        """Llamado cuando termina la descarga"""
        self.is_running = False
        self.set_buttons_state(False, is_video)
        
        if is_video:
            self.vid_keyword_entry.config(state=tk.NORMAL)
            self.update_status("Descarga finalizada", is_video=True)
            self.log("Proceso completado", "SUCCESS", is_video=True)
        else:
            self.img_keyword_entry.config(state=tk.NORMAL)
            self.update_status("Descarga finalizada", is_video=False)
            self.log("Proceso completado", "SUCCESS", is_video=False)
        
    def stop_download(self):
        """Detiene el proceso de descarga"""
        if self.is_running:
            self.log("Deteniendo descarga...", "WARNING", is_video=True)
            self.log("Deteniendo descarga...", "WARNING", is_video=False)
            self.is_running = False
            self.update_status("Deteniendo...", is_video=True)
            self.update_status("Deteniendo...", is_video=False)
            
            if self.downloader:
                self.downloader.stop()
