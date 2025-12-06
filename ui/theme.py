"""Темная тема для приложения"""


class DarkTheme:
    """Современная темная тема в стиле macOS"""
    COLORS = {
        'bg_primary': '#0d1117',  # Более темный фон
        'bg_secondary': '#161b22',
        'bg_tertiary': '#21262d',
        'text_primary': '#f0f6fc',
        'text_secondary': '#8b949e',
        'text_highlight': '#58a6ff',
        'accent': '#1f6feb',  # Яркий синий
        'accent_hover': '#388bfd',
        'accent_light': '#30363d',
        'success': '#3fb950',
        'warning': '#d29922',
        'error': '#f85149',
        'border': '#30363d',
        'border_light': '#21262d',
        'card_bg': '#161b22',
        'card_bg_hover': '#1c2128',
        'tree_bg': '#0d1117',
        'tree_selected': '#1f6feb',
        'shadow': '#000000',
        'gradient_start': '#1f6feb',
        'gradient_end': '#8957e5',
    }
    
    FONTS = {
        'title': ('SF Pro Display', 22, 'bold'),
        'subtitle': ('SF Pro Display', 16, 'bold'),
        'body': ('SF Pro Text', 13),
        'small': ('SF Pro Text', 11),
        'mono': ('SF Mono', 12),
        'icon': ('SF Pro Display', 28),
    }


