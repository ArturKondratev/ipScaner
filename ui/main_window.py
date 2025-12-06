"""Главное окно приложения"""

import tkinter as tk
from tkinter import ttk, filedialog
import threading
import queue
import json
import csv
from datetime import datetime
from typing import Optional

from models.device import DeviceInfo
from scanner.network_scanner import NetworkScannerPro
from ui.theme import DarkTheme


class MacNetworkScannerPro:
    """Главное окно приложения"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("🌐 Network Scanner Pro")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # Инициализация
        self.scanner = NetworkScannerPro()
        self.theme = DarkTheme()
        self.scanning = False
        self.scan_thread = None
        self.result_queue = queue.Queue()
        self.selected_device = None
        self.current_device_ip = None  # IP текущего выбранного устройства
        
        # Настройка темы
        self.setup_theme()
        
        # Создание интерфейса
        self.create_widgets()
        
        # Запуск обработки очереди
        self.process_queue()
        
        # Центрирование окна
        self.center_window()
    
    def setup_theme(self):
        """Настройка современной темной темы"""
        self.root.configure(bg=self.theme.COLORS['bg_primary'])
        
        # Создаем стили
        style = ttk.Style()
        style.theme_use('clam')
        
        # Настраиваем стили для виджетов
        style.configure(
            'Title.TLabel',
            font=self.theme.FONTS['title'],
            background=self.theme.COLORS['bg_primary'],
            foreground=self.theme.COLORS['text_primary']
        )
        
        style.configure(
            'Subtitle.TLabel',
            font=self.theme.FONTS['subtitle'],
            background=self.theme.COLORS['bg_primary'],
            foreground=self.theme.COLORS['text_highlight']
        )
        
        style.configure(
            'Card.TFrame',
            background=self.theme.COLORS['card_bg'],
            relief='flat',
            borderwidth=0
        )
        
        style.configure(
            'InfoCard.TFrame',
            background=self.theme.COLORS['bg_tertiary'],
            relief='flat',
            borderwidth=1
        )
        
        # Улучшенные кнопки
        style.configure(
            'Primary.TButton',
            font=self.theme.FONTS['body'],
            background=self.theme.COLORS['accent'],
            foreground=self.theme.COLORS['text_primary'],
            borderwidth=0,
            focuscolor='none',
            padding=(20, 10)
        )
        
        style.map(
            'Primary.TButton',
            background=[('active', self.theme.COLORS['accent_hover']),
                       ('pressed', self.theme.COLORS['accent'])],
            lightcolor=[('', self.theme.COLORS['accent'])],
            darkcolor=[('', self.theme.COLORS['accent'])]
        )
        
        style.configure(
            'Secondary.TButton',
            font=self.theme.FONTS['body'],
            background=self.theme.COLORS['accent_light'],
            foreground=self.theme.COLORS['text_primary'],
            borderwidth=1,
            bordercolor=self.theme.COLORS['border'],
            focuscolor='none',
            padding=(15, 8)
        )
        
        style.map(
            'Secondary.TButton',
            background=[('active', self.theme.COLORS['card_bg_hover'])],
            bordercolor=[('active', self.theme.COLORS['border_light'])]
        )
        
        # Настройка Treeview
        style.configure(
            'Dark.Treeview',
            background=self.theme.COLORS['tree_bg'],
            foreground=self.theme.COLORS['text_primary'],
            fieldbackground=self.theme.COLORS['tree_bg'],
            borderwidth=0,
            font=self.theme.FONTS['body'],
            rowheight=28
        )
        
        style.configure(
            'Dark.Treeview.Heading',
            background=self.theme.COLORS['bg_tertiary'],
            foreground=self.theme.COLORS['text_secondary'],
            relief='flat',
            font=self.theme.FONTS['small'],
            borderwidth=0,
            padding=(5, 8)
        )
        
        style.map(
            'Dark.Treeview',
            background=[('selected', self.theme.COLORS['tree_selected'])],
            foreground=[('selected', self.theme.COLORS['text_primary'])]
        )
        
        # Настройка скроллбара для детальной панели
        style.configure(
            'Custom.Vertical.TScrollbar',
            background=self.theme.COLORS['bg_tertiary'],
            troughcolor=self.theme.COLORS['card_bg'],
            borderwidth=0,
            arrowcolor=self.theme.COLORS['text_secondary'],
            darkcolor=self.theme.COLORS['bg_tertiary'],
            lightcolor=self.theme.COLORS['bg_tertiary'],
            width=10
        )
        
        style.map(
            'Custom.Vertical.TScrollbar',
            background=[('active', self.theme.COLORS['border'])],
            arrowcolor=[('active', self.theme.COLORS['text_primary'])]
        )
    
    def create_widgets(self):
        """Создание всех виджетов"""
        # Главный контейнер с отступами
        main_container = tk.Frame(self.root, bg=self.theme.COLORS['bg_primary'])
        main_container.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        # Верхняя панель с градиентным эффектом
        self.create_header(main_container)
        
        # Разделитель
        separator = tk.Frame(main_container, bg=self.theme.COLORS['border'], height=1)
        separator.pack(fill=tk.X, pady=(0, 20))
        
        # Основное содержание
        content_frame = tk.Frame(main_container, bg=self.theme.COLORS['bg_primary'])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0, 20))
        
        # Левая панель - сканирование
        left_panel = self.create_scan_panel(content_frame)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))
        
        # Правая панель - детали
        right_panel = self.create_details_panel(content_frame)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(12, 0))
        
        # Нижняя панель
        self.create_footer(main_container)
    
    def create_header(self, parent):
        """Создание современной верхней панели"""
        # Header с градиентным фоном
        header_frame = tk.Frame(parent, bg=self.theme.COLORS['bg_secondary'], height=80)
        header_frame.pack(fill=tk.X, pady=(0, 0))
        header_frame.pack_propagate(False)
        
        # Внутренний контейнер
        header_content = tk.Frame(header_frame, bg=self.theme.COLORS['bg_secondary'])
        header_content.pack(fill=tk.BOTH, expand=True, padx=24, pady=16)
        
        # Левая часть - заголовок
        title_frame = tk.Frame(header_content, bg=self.theme.COLORS['bg_secondary'])
        title_frame.pack(side=tk.LEFT, fill=tk.Y)
        
        # Иконка с градиентным эффектом
        icon_frame = tk.Frame(title_frame, bg=self.theme.COLORS['accent'], width=48, height=48)
        icon_frame.pack(side=tk.LEFT, padx=(0, 16))
        icon_frame.pack_propagate(False)
        
        icon_label = tk.Label(
            icon_frame,
            text="🌐",
            font=('Arial', 28),
            bg=self.theme.COLORS['accent'],
            fg=self.theme.COLORS['text_primary']
        )
        icon_label.pack(expand=True)
        
        # Текст заголовка
        title_container = tk.Frame(title_frame, bg=self.theme.COLORS['bg_secondary'])
        title_container.pack(side=tk.LEFT, fill=tk.Y)
        
        title_label = tk.Label(
            title_container,
            text="Network Scanner Pro",
            font=self.theme.FONTS['title'],
            bg=self.theme.COLORS['bg_secondary'],
            fg=self.theme.COLORS['text_primary']
        )
        title_label.pack(anchor=tk.W)
        
        subtitle_label = tk.Label(
            title_container,
            text="Professional Network Discovery Tool",
            font=self.theme.FONTS['small'],
            bg=self.theme.COLORS['bg_secondary'],
            fg=self.theme.COLORS['text_secondary']
        )
        subtitle_label.pack(anchor=tk.W, pady=(2, 0))
        
        # Правая часть - кнопки управления
        controls_frame = tk.Frame(header_content, bg=self.theme.COLORS['bg_secondary'])
        controls_frame.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.scan_btn = ttk.Button(
            controls_frame,
            text="▶ Start Scan",
            style='Primary.TButton',
            command=self.start_scan
        )
        self.scan_btn.pack(side=tk.LEFT, padx=(0, 8))
        
        self.stop_btn = ttk.Button(
            controls_frame,
            text="⏹ Stop",
            style='Secondary.TButton',
            command=self.stop_scan,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 8))
        
        export_btn = ttk.Button(
            controls_frame,
            text="📊 Export",
            style='Secondary.TButton',
            command=self.export_results
        )
        export_btn.pack(side=tk.LEFT)
    
    def create_scan_panel(self, parent):
        """Создание панели сканирования"""
        # Основная панель с карточкой
        panel = tk.Frame(parent, bg=self.theme.COLORS['bg_primary'])
        panel.pack_propagate(False)
        
        # Карточка панели
        card = tk.Frame(panel, bg=self.theme.COLORS['card_bg'], relief='flat')
        card.pack(fill=tk.BOTH, expand=True)
        
        # Заголовок панели с разделителем
        panel_header = tk.Frame(card, bg=self.theme.COLORS['card_bg'])
        panel_header.pack(fill=tk.X, padx=24, pady=(24, 16))
        
        title_frame = tk.Frame(panel_header, bg=self.theme.COLORS['card_bg'])
        title_frame.pack(side=tk.LEFT)
        
        tk.Label(
            title_frame,
            text="Network Scan",
            font=self.theme.FONTS['subtitle'],
            bg=self.theme.COLORS['card_bg'],
            fg=self.theme.COLORS['text_primary']
        ).pack(side=tk.LEFT)
        
        # Статус индикатор
        status_frame = tk.Frame(panel_header, bg=self.theme.COLORS['card_bg'])
        status_frame.pack(side=tk.RIGHT)
        
        # Индикатор статуса (круг)
        self.status_indicator = tk.Canvas(
            status_frame,
            width=12,
            height=12,
            bg=self.theme.COLORS['card_bg'],
            highlightthickness=0
        )
        self.status_indicator.pack(side=tk.LEFT, padx=(0, 8))
        self.status_indicator.create_oval(2, 2, 10, 10, fill=self.theme.COLORS['success'], outline='')
        
        self.status_label = tk.Label(
            status_frame,
            text="Ready",
            font=self.theme.FONTS['small'],
            bg=self.theme.COLORS['card_bg'],
            fg=self.theme.COLORS['success']
        )
        self.status_label.pack(side=tk.LEFT)
        
        # Разделитель
        separator = tk.Frame(card, bg=self.theme.COLORS['border'], height=1)
        separator.pack(fill=tk.X, padx=24)
        
        # Информация о сети
        self.create_network_info(card)
        
        # Разделитель перед таблицей
        separator2 = tk.Frame(card, bg=self.theme.COLORS['border'], height=1)
        separator2.pack(fill=tk.X, padx=24, pady=(16, 0))
        
        # Таблица устройств
        self.create_devices_table(card)
        
        return panel
    
    def create_network_info(self, parent):
        """Создание блока информации о сети в виде карточки"""
        # Контейнер для карточки информации
        info_container = tk.Frame(parent, bg=self.theme.COLORS['card_bg'])
        info_container.pack(fill=tk.X, padx=24, pady=16)
        
        # Карточка с фоном
        info_card = tk.Frame(
            info_container,
            bg=self.theme.COLORS['bg_tertiary'],
            relief='flat'
        )
        info_card.pack(fill=tk.X, padx=0, pady=0)
        
        # Заголовок карточки
        card_header = tk.Frame(info_card, bg=self.theme.COLORS['bg_tertiary'])
        card_header.pack(fill=tk.X, padx=16, pady=(16, 12))
        
        tk.Label(
            card_header,
            text="Network Information",
            font=self.theme.FONTS['small'],
            bg=self.theme.COLORS['bg_tertiary'],
            fg=self.theme.COLORS['text_secondary']
        ).pack(anchor=tk.W)
        
        # Получаем информацию о сети
        network_info = self.scanner.get_network_info()
        
        # Создаем сетку для информации
        rows = [
            ("Local IP:", network_info['local_ip']),
            ("Gateway:", network_info['gateway']),
            ("Netmask:", network_info['netmask']),
            ("Hostname:", network_info['hostname']),
            ("DNS:", ", ".join(network_info['dns_servers']) if network_info['dns_servers'] else "Unknown")
        ]
        
        info_content = tk.Frame(info_card, bg=self.theme.COLORS['bg_tertiary'])
        info_content.pack(fill=tk.X, padx=16, pady=(0, 16))
        
        for i, (label, value) in enumerate(rows):
            row_frame = tk.Frame(info_content, bg=self.theme.COLORS['bg_tertiary'])
            row_frame.pack(fill=tk.X, pady=6)
            
            tk.Label(
                row_frame,
                text=label,
                font=self.theme.FONTS['small'],
                bg=self.theme.COLORS['bg_tertiary'],
                fg=self.theme.COLORS['text_secondary'],
                width=12,
                anchor='w'
            ).pack(side=tk.LEFT)
            
            tk.Label(
                row_frame,
                text=value if value else "Unknown",
                font=self.theme.FONTS['mono'],
                bg=self.theme.COLORS['bg_tertiary'],
                fg=self.theme.COLORS['text_primary'],
                anchor='w'
            ).pack(side=tk.LEFT, fill=tk.X, expand=True)
    
    def create_devices_table(self, parent):
        """Создание таблицы устройств"""
        table_frame = tk.Frame(parent, bg=self.theme.COLORS['card_bg'])
        table_frame.pack(fill=tk.BOTH, expand=True, padx=24, pady=(16, 24))
        
        # Заголовок таблицы
        table_header = tk.Frame(table_frame, bg=self.theme.COLORS['card_bg'])
        table_header.pack(fill=tk.X, pady=(0, 12))
        
        tk.Label(
            table_header,
            text="Discovered Devices",
            font=self.theme.FONTS['small'],
            bg=self.theme.COLORS['card_bg'],
            fg=self.theme.COLORS['text_secondary']
        ).pack(anchor=tk.W)
        
        # Контейнер для таблицы и скроллбара
        table_container = tk.Frame(table_frame, bg=self.theme.COLORS['card_bg'])
        table_container.pack(fill=tk.BOTH, expand=True)
        
        # Создаем Treeview
        columns = (
            "ip", "hostname", "vendor", "os", "status", 
            "response", "ports", "mac", "last_seen"
        )
        
        # Настройка заголовков
        headers = {
            "ip": "IP Address",
            "hostname": "Hostname",
            "vendor": "Vendor",
            "os": "OS",
            "status": "Status",
            "response": "Response",
            "ports": "Open Ports",
            "mac": "MAC Address",
            "last_seen": "Last Seen"
        }
        
        widths = {
            "ip": 120,
            "hostname": 150,
            "vendor": 120,
            "os": 100,
            "status": 80,
            "response": 80,
            "ports": 100,
            "mac": 140,
            "last_seen": 100
        }
        
        self.tree = ttk.Treeview(
            table_container,
            columns=columns,
            show="headings",
            style='Dark.Treeview',
            selectmode='browse'
        )
        
        for col in columns:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=widths[col], minwidth=50)
        
        # Полоса прокрутки
        scrollbar = ttk.Scrollbar(
            table_container,
            orient=tk.VERTICAL,
            command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Привязка события выбора
        self.tree.bind('<<TreeviewSelect>>', self.on_device_select)
    
    def create_details_panel(self, parent):
        """Создание панели деталей устройства"""
        # Основная панель
        panel = tk.Frame(parent, bg=self.theme.COLORS['bg_primary'])
        
        # Карточка панели
        card = tk.Frame(panel, bg=self.theme.COLORS['card_bg'], relief='flat')
        card.pack(fill=tk.BOTH, expand=True)
        
        # Заголовок с разделителем и кнопкой обновления
        panel_header = tk.Frame(card, bg=self.theme.COLORS['card_bg'])
        panel_header.pack(fill=tk.X, padx=24, pady=(24, 16))
        
        tk.Label(
            panel_header,
            text="Device Details",
            font=self.theme.FONTS['subtitle'],
            bg=self.theme.COLORS['card_bg'],
            fg=self.theme.COLORS['text_primary']
        ).pack(side=tk.LEFT)
        
        # Кнопка обновления информации
        self.refresh_btn = ttk.Button(
            panel_header,
            text="🔄 Refresh",
            style='Secondary.TButton',
            command=self.refresh_device_info,
            state=tk.DISABLED
        )
        self.refresh_btn.pack(side=tk.RIGHT)
        
        # Разделитель
        separator = tk.Frame(card, bg=self.theme.COLORS['border'], height=1)
        separator.pack(fill=tk.X, padx=24)
        
        # Контейнер для деталей
        self.details_container = tk.Frame(card, bg=self.theme.COLORS['card_bg'])
        self.details_container.pack(fill=tk.BOTH, expand=True, padx=24, pady=16)
        
        # Изначальное сообщение
        self.show_no_selection()
        
        return panel
    
    def create_footer(self, parent):
        """Создание нижней панели"""
        # Разделитель перед футером
        separator = tk.Frame(parent, bg=self.theme.COLORS['border'], height=1)
        separator.pack(fill=tk.X, padx=24, pady=(0, 0))
        
        footer_frame = tk.Frame(parent, bg=self.theme.COLORS['bg_secondary'], height=48)
        footer_frame.pack(fill=tk.X, pady=(0, 0))
        footer_frame.pack_propagate(False)
        
        footer_content = tk.Frame(footer_frame, bg=self.theme.COLORS['bg_secondary'])
        footer_content.pack(fill=tk.BOTH, expand=True, padx=24, pady=12)
        
        # Статистика
        stats_frame = tk.Frame(footer_content, bg=self.theme.COLORS['bg_secondary'])
        stats_frame.pack(side=tk.LEFT)
        
        self.stats_label = tk.Label(
            stats_frame,
            text="Devices: 0 | Online: 0 | Status: Ready",
            font=self.theme.FONTS['small'],
            bg=self.theme.COLORS['bg_secondary'],
            fg=self.theme.COLORS['text_secondary']
        )
        self.stats_label.pack(side=tk.LEFT)
        
        # Время
        time_frame = tk.Frame(footer_content, bg=self.theme.COLORS['bg_secondary'])
        time_frame.pack(side=tk.RIGHT)
        
        self.time_label = tk.Label(
            time_frame,
            text="",
            font=self.theme.FONTS['small'],
            bg=self.theme.COLORS['bg_secondary'],
            fg=self.theme.COLORS['text_secondary']
        )
        self.time_label.pack(side=tk.LEFT)
        
        # Обновление времени
        self.update_time()
    
    def show_no_selection(self):
        """Показать сообщение о отсутствии выбора"""
        self.current_device_ip = None
        self.refresh_btn.config(state=tk.DISABLED)
        
        for widget in self.details_container.winfo_children():
            widget.destroy()
        
        empty_frame = tk.Frame(self.details_container, bg=self.theme.COLORS['card_bg'])
        empty_frame.pack(expand=True, fill=tk.BOTH)
        
        tk.Label(
            empty_frame,
            text="📱",
            font=('Arial', 48),
            bg=self.theme.COLORS['card_bg'],
            fg=self.theme.COLORS['text_secondary']
        ).pack(pady=(40, 16))
        
        tk.Label(
            empty_frame,
            text="Select a device to view details",
            font=self.theme.FONTS['body'],
            bg=self.theme.COLORS['card_bg'],
            fg=self.theme.COLORS['text_secondary']
        ).pack()
    
    def refresh_device_info(self):
        """Обновить информацию об устройстве"""
        if not self.current_device_ip:
            return
        
        # Отключаем кнопку на время обновления
        self.refresh_btn.config(state=tk.DISABLED, text="🔄 Updating...")
        
        # Запускаем обновление в отдельном потоке
        refresh_thread = threading.Thread(
            target=self.refresh_device_thread,
            args=(self.current_device_ip,),
            daemon=True
        )
        refresh_thread.start()
    
    def refresh_device_thread(self, ip: str):
        """Поток обновления информации об устройстве"""
        try:
            # Сканируем устройство заново
            device = self.scanner.scan_device(ip)
            
            if device:
                # Обновляем информацию
                device.last_seen = datetime.now().strftime("%H:%M:%S")
                self.result_queue.put(('refresh_device', device))
            else:
                # Пробуем найти через ARP
                arp_devices = self.scanner.get_arp_devices()
                for arp_dev in arp_devices:
                    if arp_dev['ip'] == ip:
                        # Создаем устройство из ARP
                        device = DeviceInfo(ip=ip)
                        device.mac = arp_dev['mac']
                        device.vendor = self.scanner.get_mac_vendor(device.mac)
                        device.is_local = ip.startswith(('192.168.', '10.', '172.'))
                        device.status = "Online (ARP)"
                        device.hostname = self.scanner._get_hostname(ip)
                        device.last_seen = datetime.now().strftime("%H:%M:%S")
                        
                        # Пробуем ping
                        response = self.scanner._ping_device(ip)
                        if response['alive']:
                            device.status = "Online"
                            device.response_time = f"{response['time']} ms"
                            device.ttl = response['ttl']
                            device.os_guess = self.scanner._guess_os_by_ttl(response['ttl'])
                        
                        self.result_queue.put(('refresh_device', device))
                        return
                
                # Устройство не найдено
                self.result_queue.put(('refresh_error', f"Device {ip} not found"))
        
        except Exception as e:
            self.result_queue.put(('refresh_error', str(e)))
    
    def show_device_details(self, device: DeviceInfo):
        """Показать детали устройства в современном компактном стиле"""
        # Сохраняем текущее устройство для обновления
        self.current_device_ip = device.ip
        
        # Активируем кнопку обновления
        self.refresh_btn.config(state=tk.NORMAL)
        
        for widget in self.details_container.winfo_children():
            widget.destroy()
        
        # Создаем скроллируемую область с улучшенным скроллбаром
        canvas = tk.Canvas(
            self.details_container,
            bg=self.theme.COLORS['card_bg'],
            highlightthickness=0,
            borderwidth=0
        )
        scrollbar = ttk.Scrollbar(
            self.details_container,
            orient="vertical",
            command=canvas.yview,
            style='Custom.Vertical.TScrollbar'
        )
        scrollable_frame = tk.Frame(canvas, bg=self.theme.COLORS['card_bg'])
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        # Привязка колесика мыши (поддержка macOS и Windows)
        def _on_mousewheel(event):
            if event.num == 4 or event.delta > 0:
                canvas.yview_scroll(-1, "units")
            elif event.num == 5 or event.delta < 0:
                canvas.yview_scroll(1, "units")
        
        # Для Windows/Linux
        canvas.bind("<MouseWheel>", _on_mousewheel)
        # Для macOS
        canvas.bind("<Button-4>", _on_mousewheel)
        canvas.bind("<Button-5>", _on_mousewheel)
        
        # Фокус для canvas чтобы колесико работало
        canvas.bind("<Enter>", lambda e: canvas.focus_set())
        canvas.bind("<Leave>", lambda e: canvas.master.focus_set())
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Компактный заголовок устройства
        header_card = tk.Frame(
            scrollable_frame,
            bg=self.theme.COLORS['bg_tertiary'],
            relief='flat'
        )
        header_card.pack(fill=tk.X, pady=(0, 10), padx=0)
        
        header_content = tk.Frame(header_card, bg=self.theme.COLORS['bg_tertiary'])
        header_content.pack(fill=tk.X, padx=12, pady=10)
        
        # Компактная иконка устройства
        icon_frame = tk.Frame(header_content, bg=self.theme.COLORS['accent'], width=40, height=40)
        icon_frame.pack(side=tk.LEFT, padx=(0, 10))
        icon_frame.pack_propagate(False)
        
        device_icon = tk.Label(
            icon_frame,
            text="🖥️" if device.is_local else "🌐",
            font=('Arial', 22),
            bg=self.theme.COLORS['accent'],
            fg=self.theme.COLORS['text_primary']
        )
        device_icon.pack(expand=True)
        
        # Информация об устройстве
        device_info_frame = tk.Frame(header_content, bg=self.theme.COLORS['bg_tertiary'])
        device_info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Имя устройства
        device_name = device.hostname if device.hostname != "Unknown" and device.hostname != device.ip else "Device"
        name_label = tk.Label(
            device_info_frame,
            text=device_name,
            font=('Helvetica', 13, 'bold'),
            bg=self.theme.COLORS['bg_tertiary'],
            fg=self.theme.COLORS['text_primary'],
            anchor='w'
        )
        name_label.pack(anchor=tk.W)
        
        # IP адрес и статус в одной строке
        info_row = tk.Frame(device_info_frame, bg=self.theme.COLORS['bg_tertiary'])
        info_row.pack(anchor=tk.W, pady=(3, 0))
        
        ip_label = tk.Label(
            info_row,
            text=device.ip,
            font=self.theme.FONTS['mono'],
            bg=self.theme.COLORS['bg_tertiary'],
            fg=self.theme.COLORS['text_highlight'],
            anchor='w'
        )
        ip_label.pack(side=tk.LEFT)
        
        # Статус с индикатором
        status_color = self.theme.COLORS['success'] if "Online" in device.status else self.theme.COLORS['error']
        status_indicator = tk.Canvas(
            info_row,
            width=8,
            height=8,
            bg=self.theme.COLORS['bg_tertiary'],
            highlightthickness=0
        )
        status_indicator.pack(side=tk.LEFT, padx=(10, 6))
        status_indicator.create_oval(1, 1, 7, 7, fill=status_color, outline='')
        
        status_label = tk.Label(
            info_row,
            text=device.status,
            font=self.theme.FONTS['small'],
            bg=self.theme.COLORS['bg_tertiary'],
            fg=status_color
        )
        status_label.pack(side=tk.LEFT)
        
        # Секция: Сетевая информация
        self._create_info_section(
            scrollable_frame,
            "Network Information",
            "🌐",
            [
                ("IP Address", device.ip, "🔢"),
                ("MAC Address", device.mac, "📡"),
                ("Vendor", device.vendor, "🏭"),
                ("Local Network", "Yes" if device.is_local else "No", "🏠"),
            ]
        )
        
        # Секция: Системная информация
        self._create_info_section(
            scrollable_frame,
            "System Information",
            "💻",
            [
                ("Operating System", device.os_guess, "🖥️"),
                ("Response Time", device.response_time, "⚡"),
                ("TTL", str(device.ttl), "📊"),
                ("Last Seen", device.last_seen, "🕐"),
            ]
        )
        
        # Секция: Порты (компактная)
        ports_section = tk.Frame(scrollable_frame, bg=self.theme.COLORS['card_bg'])
        ports_section.pack(fill=tk.X, pady=(0, 10))
        
        section_header = tk.Frame(ports_section, bg=self.theme.COLORS['card_bg'])
        section_header.pack(fill=tk.X, pady=(0, 8))
        
        tk.Label(
            section_header,
            text="🔌 Ports",
            font=self.theme.FONTS['small'],
            bg=self.theme.COLORS['card_bg'],
            fg=self.theme.COLORS['text_secondary']
        ).pack(anchor=tk.W)
        
        ports_card = tk.Frame(
            ports_section,
            bg=self.theme.COLORS['bg_tertiary'],
            relief='flat'
        )
        ports_card.pack(fill=tk.X)
        
        ports_content = tk.Frame(ports_card, bg=self.theme.COLORS['bg_tertiary'])
        ports_content.pack(fill=tk.X, padx=12, pady=10)
        
        if device.ports:
            # Компактные теги портов
            ports_frame = tk.Frame(ports_content, bg=self.theme.COLORS['bg_tertiary'])
            ports_frame.pack(fill=tk.X)
            
            for i, port in enumerate(device.ports):
                port_tag = tk.Frame(
                    ports_frame,
                    bg=self.theme.COLORS['accent'],
                    relief='flat'
                )
                port_tag.pack(side=tk.LEFT, padx=(0, 6), pady=(0, 6))
                
                port_label = tk.Label(
                    port_tag,
                    text=str(port),
                    font=('Monaco', 10),
                    bg=self.theme.COLORS['accent'],
                    fg=self.theme.COLORS['text_primary'],
                    padx=8,
                    pady=4
                )
                port_label.pack()
        else:
            tk.Label(
                ports_content,
                text="No open ports",
                font=self.theme.FONTS['small'],
                bg=self.theme.COLORS['bg_tertiary'],
                fg=self.theme.COLORS['text_secondary']
            ).pack(anchor=tk.W)
        
        # Размещаем canvas и улучшенный scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y", padx=(4, 0))
    
    def _create_info_section(self, parent, title, icon, items):
        """Создать компактную секцию информации с карточками"""
        section = tk.Frame(parent, bg=self.theme.COLORS['card_bg'])
        section.pack(fill=tk.X, pady=(0, 10))
        
        # Компактный заголовок секции
        section_header = tk.Frame(section, bg=self.theme.COLORS['card_bg'])
        section_header.pack(fill=tk.X, pady=(0, 8))
        
        tk.Label(
            section_header,
            text=f"{icon} {title}",
            font=self.theme.FONTS['small'],
            bg=self.theme.COLORS['card_bg'],
            fg=self.theme.COLORS['text_secondary']
        ).pack(anchor=tk.W)
        
        # Компактная карточка с информацией
        info_card = tk.Frame(
            section,
            bg=self.theme.COLORS['bg_tertiary'],
            relief='flat'
        )
        info_card.pack(fill=tk.X)
        
        content = tk.Frame(info_card, bg=self.theme.COLORS['bg_tertiary'])
        content.pack(fill=tk.X, padx=12, pady=10)
        
        # Создаем компактные строки информации
        for i, (label, value, item_icon) in enumerate(items):
            row = tk.Frame(content, bg=self.theme.COLORS['bg_tertiary'])
            row.pack(fill=tk.X, pady=6 if i < len(items) - 1 else 0)
            
            # Компактная иконка поля
            icon_label = tk.Label(
                row,
                text=item_icon,
                font=('Arial', 12),
                bg=self.theme.COLORS['bg_tertiary'],
                fg=self.theme.COLORS['text_secondary'],
                width=2
            )
            icon_label.pack(side=tk.LEFT, padx=(0, 8))
            
            # Метка (компактная)
            tk.Label(
                row,
                text=label,
                font=self.theme.FONTS['small'],
                bg=self.theme.COLORS['bg_tertiary'],
                fg=self.theme.COLORS['text_secondary'],
                width=14,
                anchor='w'
            ).pack(side=tk.LEFT, padx=(0, 10))
            
            # Значение
            value_label = tk.Label(
                row,
                text=value if value else "Unknown",
                font=self.theme.FONTS['mono'],
                bg=self.theme.COLORS['bg_tertiary'],
                fg=self.theme.COLORS['text_primary'],
                anchor='w'
            )
            value_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
            
            # Компактный разделитель (кроме последнего элемента)
            if i < len(items) - 1:
                separator = tk.Frame(
                    content,
                    bg=self.theme.COLORS['border'],
                    height=1
                )
                separator.pack(fill=tk.X, pady=(6, 0))
    
    def start_scan(self):
        """Начало сканирования"""
        if self.scanning:
            return
        
        self.scanning = True
        self.scan_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_label.config(
            text="Scanning...",
            fg=self.theme.COLORS['warning']
        )
        # Обновляем индикатор
        self.status_indicator.delete("all")
        self.status_indicator.create_oval(2, 2, 10, 10, fill=self.theme.COLORS['warning'], outline='')
        
        # Очищаем таблицу
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Запускаем сканирование в отдельном потоке
        self.scan_thread = threading.Thread(
            target=self.scan_network_thread,
            daemon=True
        )
        self.scan_thread.start()
    
    def scan_network_thread(self):
        """Поток сканирования сети с улучшенным обнаружением"""
        try:
            # Используем комплексное сканирование: ARP + Ping
            devices = self.scanner.scan_network_comprehensive()
            
            # Отправляем найденные устройства в очередь
            for device in devices:
                if self.scanner.stop_event.is_set():
                    break
                self.result_queue.put(('device', device))
            
            # Сигнал о завершении
            self.result_queue.put(('complete', None))
            
        except Exception as e:
            self.result_queue.put(('error', str(e)))
    
    def stop_scan(self):
        """Остановка сканирования"""
        if self.scanning:
            self.scanner.stop_event.set()
            self.scanning = False
            self.status_label.config(
                text="Stopped",
                fg=self.theme.COLORS['error']
            )
            # Обновляем индикатор
            self.status_indicator.delete("all")
            self.status_indicator.create_oval(2, 2, 10, 10, fill=self.theme.COLORS['error'], outline='')
            self.scan_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
    
    def process_queue(self):
        """Обработка очереди результатов"""
        try:
            while True:
                try:
                    msg_type, data = self.result_queue.get_nowait()
                    
                    if msg_type == 'device':
                        self.add_device_to_table(data)
                    elif msg_type == 'complete':
                        self.on_scan_complete()
                    elif msg_type == 'error':
                        self.on_scan_error(data)
                    elif msg_type == 'refresh_device':
                        self.on_device_refreshed(data)
                    elif msg_type == 'refresh_error':
                        self.on_refresh_error(data)
                        
                except queue.Empty:
                    break
                    
        except Exception as e:
            print(f"Queue error: {e}")
        
        # Планируем следующую проверку
        self.root.after(100, self.process_queue)
    
    def on_device_refreshed(self, device: DeviceInfo):
        """Обработка обновления информации об устройстве"""
        # Обновляем отображение деталей
        self.show_device_details(device)
        self.selected_device = device
        
        # Обновляем запись в таблице, если устройство там есть
        for item in self.tree.get_children():
            values = self.tree.item(item)['values']
            if values[0] == device.ip:
                # Обновляем значения в таблице
                hostname = device.hostname
                if len(hostname) > 20:
                    hostname = hostname[:17] + "..."
                
                vendor = device.vendor
                if len(vendor) > 15:
                    vendor = vendor[:12] + "..."
                
                ports = ", ".join(map(str, device.ports[:2]))
                if len(device.ports) > 2:
                    ports += f"... (+{len(device.ports)-2})"
                
                new_values = (
                    device.ip,
                    hostname,
                    vendor,
                    device.os_guess,
                    device.status,
                    device.response_time,
                    ports,
                    device.mac,
                    device.last_seen
                )
                
                self.tree.item(item, values=new_values)
                break
        else:
            # Если устройства нет в таблице, добавляем его
            self.add_device_to_table(device)
        
        # Восстанавливаем кнопку
        self.refresh_btn.config(state=tk.NORMAL, text="🔄 Refresh")
        
        # Обновляем статистику
        self.update_stats()
    
    def on_refresh_error(self, error: str):
        """Обработка ошибки обновления"""
        # Восстанавливаем кнопку
        self.refresh_btn.config(state=tk.NORMAL, text="🔄 Refresh")
        
        # Показываем сообщение об ошибке (можно добавить уведомление)
        print(f"Refresh error: {error}")
    
    def add_device_to_table(self, device: DeviceInfo):
        """Добавление устройства в таблицу"""
        # Обрезаем длинные значения для таблицы
        hostname = device.hostname
        if len(hostname) > 20:
            hostname = hostname[:17] + "..."
        
        vendor = device.vendor
        if len(vendor) > 15:
            vendor = vendor[:12] + "..."
        
        ports = ", ".join(map(str, device.ports[:2]))
        if len(device.ports) > 2:
            ports += f"... (+{len(device.ports)-2})"
        
        values = (
            device.ip,
            hostname,
            vendor,
            device.os_guess,
            device.status,
            device.response_time,
            ports,
            device.mac,
            device.last_seen
        )
        
        item = self.tree.insert("", tk.END, values=values)
        
        # Обновляем статистику
        self.update_stats()
    
    def on_device_select(self, event):
        """Обработка выбора устройства в таблице"""
        selection = self.tree.selection()
        if not selection:
            self.show_no_selection()
            return
        
        item = selection[0]
        values = self.tree.item(item)['values']
        
        # Создаем объект DeviceInfo из значений таблицы
        device = DeviceInfo(
            ip=values[0],
            hostname=values[1],
            vendor=values[2],
            os_guess=values[3],
            status=values[4],
            response_time=values[5],
            mac=values[7],
            last_seen=values[8]
        )
        
        # Для портов - создаем список из строки
        ports_str = values[6]
        if ports_str and ports_str != "None":
            # Извлекаем числа из строки портов
            port_numbers = []
            for part in ports_str.split(','):
                part = part.strip()
                if part.endswith('...'):
                    part = part[:-3]
                if part.startswith('(+'):
                    continue
                if part.isdigit():
                    port_numbers.append(int(part))
            device.ports = port_numbers
        
        self.show_device_details(device)
        self.selected_device = device
    
    def on_scan_complete(self):
        """Обработка завершения сканирования"""
        self.scanning = False
        self.scanner.stop_event.clear()
        self.scan_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        
        device_count = len(self.tree.get_children())
        self.status_label.config(
            text=f"Complete: {device_count} devices found",
            fg=self.theme.COLORS['success']
        )
        # Обновляем индикатор
        self.status_indicator.delete("all")
        self.status_indicator.create_oval(2, 2, 10, 10, fill=self.theme.COLORS['success'], outline='')
    
    def on_scan_error(self, error):
        """Обработка ошибки сканирования"""
        self.scanning = False
        self.scan_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_label.config(
            text=f"Error: {error[:30]}...",
            fg=self.theme.COLORS['error']
        )
        # Обновляем индикатор
        self.status_indicator.delete("all")
        self.status_indicator.create_oval(2, 2, 10, 10, fill=self.theme.COLORS['error'], outline='')
    
    def update_stats(self):
        """Обновление статистики"""
        device_count = len(self.tree.get_children())
        online_count = sum(1 for item in self.tree.get_children() 
                          if self.tree.item(item)['values'][4] == "Online")
        
        status = "Scanning..." if self.scanning else "Ready"
        self.stats_label.config(
            text=f"Devices: {device_count} | Online: {online_count} | Status: {status}"
        )
    
    def update_time(self):
        """Обновление времени"""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.config(text=current_time)
        self.root.after(1000, self.update_time)
    
    def export_results(self):
        """Экспорт результатов"""
        devices = []
        for item in self.tree.get_children():
            values = self.tree.item(item)['values']
            devices.append({
                'ip': values[0],
                'hostname': values[1],
                'vendor': values[2],
                'os': values[3],
                'status': values[4],
                'response_time': values[5],
                'mac': values[7],
                'last_seen': values[8]
            })
        
        if not devices:
            self.status_label.config(
                text="No data to export",
                fg=self.theme.COLORS['warning']
            )
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[
                ("JSON files", "*.json"),
                ("CSV files", "*.csv"),
                ("All files", "*.*")
            ],
            title="Export Scan Results"
        )
        
        if filename:
            try:
                if filename.endswith('.json'):
                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump(devices, f, indent=2, ensure_ascii=False)
                else:
                    with open(filename, 'w', newline='', encoding='utf-8') as f:
                        writer = csv.DictWriter(f, fieldnames=devices[0].keys())
                        writer.writeheader()
                        writer.writerows(devices)
                
                self.status_label.config(
                    text="✓ Exported successfully",
                    fg=self.theme.COLORS['success']
                )
            except Exception as e:
                self.status_label.config(
                    text=f"✗ Export error: {str(e)[:30]}",
                    fg=self.theme.COLORS['error']
                )
    
    def center_window(self):
        """Центрирование окна"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def on_closing(self):
        """Обработка закрытия окна"""
        self.stop_scan()
        self.root.destroy()


