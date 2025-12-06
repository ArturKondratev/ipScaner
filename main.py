#!/usr/bin/env python3
"""
Network Scanner Pro for macOS - No Dependencies Version
Точка входа в приложение
"""

import tkinter as tk
import platform

from ui.main_window import MacNetworkScannerPro


def main():
    """Точка входа"""
    root = tk.Tk()
    
    # Скрыть окно во время загрузки
    root.withdraw()
    
    # Настройка для macOS
    if platform.system() == 'Darwin':
        # Включаем поддержку Retina дисплеев
        root.tk.call('tk', 'scaling', 2.0)
    
    # Создать приложение
    app = MacNetworkScannerPro(root)
    
    # Показать окно
    root.deiconify()
    
    # Обработка закрытия
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    root.mainloop()


if __name__ == "__main__":
    print("🌐 Network Scanner Pro for macOS")
    print("Version 2.1 | Dark Theme | No Dependencies")
    print("Starting...")
    main()


