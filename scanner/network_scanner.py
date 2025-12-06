"""Модуль сканирования сети"""

import socket
import subprocess
import platform
import re
from typing import Dict, List, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

from models.device import DeviceInfo
from .oui_database import load_oui_database


class NetworkScannerPro:
    """Продвинутый сканер сети (без netifaces)"""
    
    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=20)
        self.stop_event = threading.Event()
        self.devices_found = {}
        self.oui_db = load_oui_database()
    
    def get_mac_vendor(self, mac: str) -> str:
        """Определение производителя по MAC"""
        if not mac or mac == "Unknown":
            return "Unknown"
        
        # Нормализуем MAC
        mac = mac.upper().replace('-', ':')
        oui = ':'.join(mac.split(':')[:3])
        
        return self.oui_db.get(oui, "Unknown")
    
    def get_local_ip(self) -> str:
        """Получение локального IP без netifaces"""
        try:
            # Метод 1: через socket (кросс-платформенный)
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            pass
        
        try:
            # Метод 2: через hostname (для macOS)
            hostname = socket.gethostname()
            ip = socket.gethostbyname(hostname)
            if not ip.startswith('127.'):
                return ip
        except:
            pass
        
        try:
            # Метод 3: через ifconfig (macOS/Linux)
            result = subprocess.run(['ifconfig'], capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if 'inet ' in line and '127.0.0.1' not in line and 'broadcast' in line:
                    parts = line.strip().split()
                    ip = parts[1]
                    return ip
        except:
            pass
        
        return "127.0.0.1"
    
    def get_network_info(self) -> Dict:
        """Получение информации о сети без netifaces"""
        info = {
            'local_ip': '',
            'gateway': '',
            'netmask': '',
            'interface': 'Unknown',
            'dns_servers': [],
            'hostname': socket.gethostname()
        }
        
        try:
            info['local_ip'] = self.get_local_ip()
            
            # Получаем шлюз через netstat (macOS)
            try:
                result = subprocess.run(
                    ['netstat', '-nr'], 
                    capture_output=True, 
                    text=True
                )
                for line in result.stdout.split('\n'):
                    if 'default' in line:
                        parts = line.split()
                        if len(parts) > 1:
                            info['gateway'] = parts[1]
                            break
            except:
                pass
            
            # Получаем маску сети через ifconfig
            try:
                result = subprocess.run(
                    ['ifconfig'], 
                    capture_output=True, 
                    text=True
                )
                for line in result.stdout.split('\n'):
                    if info['local_ip'] in line and 'netmask' in line:
                        parts = line.strip().split()
                        for i, part in enumerate(parts):
                            if part == 'netmask':
                                info['netmask'] = parts[i+1]
                                break
                        break
            except:
                pass
            
            # Получаем DNS серверы
            try:
                with open('/etc/resolv.conf', 'r') as f:
                    for line in f:
                        if line.startswith('nameserver'):
                            dns = line.split()[1]
                            info['dns_servers'].append(dns)
            except:
                pass
                
        except Exception as e:
            print(f"Network info error: {e}")
        
        return info
    
    def scan_device(self, ip: str) -> Optional[DeviceInfo]:
        """Сканирование одного устройства"""
        if self.stop_event.is_set():
            return None
        
        try:
            # Ping проверка
            response = self._ping_device(ip)
            if not response['alive']:
                return None
            
            # Собираем информацию
            device = DeviceInfo(ip=ip)
            device.status = "Online"
            device.response_time = f"{response['time']} ms"
            device.ttl = response['ttl']
            
            # Определяем ОС по TTL
            device.os_guess = self._guess_os_by_ttl(response['ttl'])
            
            # Получаем MAC адрес
            device.mac = self._get_mac_address(ip)
            device.vendor = self.get_mac_vendor(device.mac)
            
            # Получаем имя хоста
            device.hostname = self._get_hostname(ip)
            
            # Проверяем локальное ли устройство
            device.is_local = ip.startswith(('192.168.', '10.', '172.'))
            
            # Сканируем порты (быстрое сканирование)
            device.ports = self._scan_ports(ip, [21, 22, 23, 80, 443, 8080, 3389])
            
            return device
            
        except Exception as e:
            print(f"Error scanning {ip}: {e}")
            return None
    
    def _ping_device(self, ip: str) -> Dict:
        """Ping устройства с получением TTL"""
        try:
            if platform.system().lower() == 'darwin':  # macOS
                cmd = ['ping', '-c', '1', '-t', '1', ip]
            else:
                cmd = ['ping', '-c', '1', '-W', '1', ip]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding='utf-8',
                timeout=2
            )
            
            if result.returncode == 0:
                # Извлекаем время и TTL
                output = result.stdout
                time_match = re.search(r'time=(\d+\.?\d*)', output)
                ttl_match = re.search(r'ttl=(\d+)', output)
                
                time = time_match.group(1) if time_match else "0"
                ttl = int(ttl_match.group(1)) if ttl_match else 64
                
                return {'alive': True, 'time': time, 'ttl': ttl}
            
        except subprocess.TimeoutExpired:
            pass
        except Exception as e:
            print(f"Ping error for {ip}: {e}")
        
        return {'alive': False, 'time': '0', 'ttl': 0}
    
    def _guess_os_by_ttl(self, ttl: int) -> str:
        """Определение ОС по TTL"""
        if ttl <= 64:
            return "Linux/Unix"
        elif ttl <= 128:
            return "Windows"
        elif ttl <= 255:
            return "Network Device"
        else:
            return "Unknown"
    
    def _get_mac_address(self, ip: str) -> str:
        """Получение MAC адреса по IP через arp"""
        try:
            # Используем arp для macOS
            result = subprocess.run(
                ['arp', '-a', ip],
                capture_output=True,
                text=True,
                timeout=2
            )
            
            if result.returncode == 0:
                output = result.stdout
                # Ищем MAC адрес в выводе
                mac_pattern = r'([0-9a-f]{1,2}[:-]){5}[0-9a-f]{1,2}'
                match = re.search(mac_pattern, output, re.IGNORECASE)
                if match:
                    mac = match.group(0).upper()
                    # Нормализуем формат
                    mac = mac.replace('-', ':')
                    return mac
        except Exception as e:
            print(f"MAC lookup error for {ip}: {e}")
        
        return "Unknown"
    
    def _get_hostname(self, ip: str) -> str:
        """Получение имени хоста"""
        try:
            # Пробуем через socket
            hostname = socket.gethostbyaddr(ip)[0]
            return hostname
        except:
            # Пробуем nslookup
            try:
                result = subprocess.run(
                    ['nslookup', ip],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                for line in result.stdout.split('\n'):
                    if 'name =' in line:
                        return line.split('=')[1].strip().rstrip('.')
            except:
                pass
        
        return ip  # Возвращаем IP если не нашли имя
    
    def _scan_ports(self, ip: str, ports: List[int]) -> List[int]:
        """Быстрое сканирование портов"""
        open_ports = []
        
        def check_port(port):
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(0.3)
                result = sock.connect_ex((ip, port))
                sock.close()
                return port if result == 0 else None
            except:
                return None
        
        # Проверяем порты в нескольких потоках
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(check_port, port) for port in ports]
            for future in as_completed(futures):
                port = future.result()
                if port:
                    open_ports.append(port)
        
        return sorted(open_ports)
    
    def get_arp_devices(self) -> List[Dict]:
        """Получение всех устройств из ARP таблицы (macOS)"""
        devices = []
        try:
            # Получаем всю ARP таблицу
            result = subprocess.run(
                ['arp', '-a'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                output = result.stdout
                # Паттерн для поиска записей ARP: IP в скобках и MAC адрес
                # Пример: ? (192.168.1.1) at aa:bb:cc:dd:ee:ff on en0 ifscope [ethernet]
                pattern = r'\? \(([0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3})\) at ([0-9a-f]{1,2}[:-]){5}[0-9a-f]{1,2}'
                
                for line in output.split('\n'):
                    match = re.search(pattern, line, re.IGNORECASE)
                    if match:
                        ip = match.group(1)
                        # Извлекаем MAC адрес
                        mac_match = re.search(r'at ([0-9a-f]{1,2}[:-]){5}[0-9a-f]{1,2}', line, re.IGNORECASE)
                        if mac_match:
                            mac = mac_match.group(0).replace('at ', '').upper()
                            mac = mac.replace('-', ':')
                            devices.append({'ip': ip, 'mac': mac})
        except Exception as e:
            print(f"ARP scan error: {e}")
        
        return devices
    
    def calculate_network_range(self, ip: str, netmask: str = None) -> tuple:
        """Вычисление диапазона сети"""
        try:
            parts = ip.split('.')
            base = '.'.join(parts[:3])
            
            # Если маска не указана, используем стандартную /24
            if not netmask or netmask == '0xffffff00' or netmask == '255.255.255.0':
                return (f"{base}.1", f"{base}.254")
            
            # Парсим маску подсети
            if netmask.startswith('0x'):
                # Шестнадцатеричная маска (macOS)
                mask_int = int(netmask, 16)
                # Подсчитываем количество бит
                bits = bin(mask_int).count('1')
            else:
                # Десятичная маска
                mask_parts = netmask.split('.')
                mask_int = sum(int(x) << (24 - i * 8) for i, x in enumerate(mask_parts))
                bits = bin(mask_int).count('1')
            
            # Вычисляем диапазон
            ip_int = sum(int(x) << (24 - i * 8) for i, x in enumerate(parts))
            network = ip_int & mask_int
            broadcast = network | ((1 << (32 - bits)) - 1)
            
            # Преобразуем обратно в IP
            def int_to_ip(ip_int):
                return '.'.join(str((ip_int >> (24 - i * 8)) & 0xFF) for i in range(4))
            
            start_ip = int_to_ip(network + 1)
            end_ip = int_to_ip(broadcast - 1)
            
            return (start_ip, end_ip)
        except:
            # Fallback на стандартный диапазон
            base = '.'.join(ip.split('.')[:3])
            return (f"{base}.1", f"{base}.254")
    
    def scan_network_comprehensive(self) -> List[DeviceInfo]:
        """Комплексное сканирование сети: ARP + Ping"""
        devices_found = {}
        
        try:
            # Метод 1: Получаем устройства из ARP таблицы (быстро и надежно)
            # Это находит все устройства, которые были в сети, даже если они не отвечают на ping
            arp_devices = self.get_arp_devices()
            for arp_dev in arp_devices:
                ip = arp_dev['ip']
                if self.stop_event.is_set():
                    break
                
                # Создаем устройство из ARP записи
                device = DeviceInfo(ip=ip)
                device.mac = arp_dev['mac']
                device.vendor = self.get_mac_vendor(device.mac)
                device.is_local = ip.startswith(('192.168.', '10.', '172.'))
                device.status = "Online"  # Если в ARP - значит было активно
                
                # Пробуем получить дополнительную информацию
                try:
                    # Быстрая проверка доступности (неблокирующая)
                    response = self._ping_device(ip)
                    if response['alive']:
                        device.response_time = f"{response['time']} ms"
                        device.ttl = response['ttl']
                        device.os_guess = self._guess_os_by_ttl(response['ttl'])
                    else:
                        # Устройство в ARP, но не отвечает на ping (может быть в спящем режиме)
                        device.response_time = "N/A"
                        device.status = "Online (ARP)"
                    
                    # Получаем hostname (может не работать для всех устройств)
                    hostname = self._get_hostname(ip)
                    if hostname and hostname != ip:
                        device.hostname = hostname
                    else:
                        # Пробуем определить по MAC или используем IP
                        device.hostname = ip
                except:
                    device.hostname = ip
                    device.response_time = "N/A"
                
                devices_found[ip] = device
            
            # Метод 2: Сканируем весь диапазон сети через ping
            local_ip = self.get_local_ip()
            network_info = self.get_network_info()
            start_ip, end_ip = self.calculate_network_range(local_ip, network_info.get('netmask'))
            
            # Извлекаем диапазон для сканирования
            start_parts = start_ip.split('.')
            end_parts = end_ip.split('.')
            base = '.'.join(start_parts[:3])
            start_num = int(start_parts[3])
            end_num = int(end_parts[3])
            
            # Сканируем диапазон параллельно
            def scan_ip(ip_num):
                if self.stop_event.is_set():
                    return None
                ip = f"{base}.{ip_num}"
                # Пропускаем если уже нашли через ARP
                if ip in devices_found:
                    return None
                return self.scan_device(ip)
            
            # Используем ThreadPoolExecutor для параллельного сканирования
            with ThreadPoolExecutor(max_workers=50) as executor:
                futures = {executor.submit(scan_ip, i): i for i in range(start_num, end_num + 1)}
                for future in as_completed(futures):
                    if self.stop_event.is_set():
                        break
                    device = future.result()
                    if device:
                        devices_found[device.ip] = device
        
        except Exception as e:
            print(f"Comprehensive scan error: {e}")
        
        return list(devices_found.values())

