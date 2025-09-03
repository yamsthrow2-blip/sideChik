"""
Virtual Assistant Tools for Computer Automation
Provides Windows interaction, web search, file operations, and system control
"""

import pyautogui
import requests
import os
import subprocess
import json
import time
from typing import Dict, List, Optional, Tuple, Any
from PIL import Image
import io
import base64
from pathlib import Path
import webbrowser
from urllib.parse import quote_plus
import psutil


class AssistantTools:
    """Virtual assistant tools for computer automation and interaction"""
    
    def __init__(self):
        # Configure pyautogui for Windows
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1
        
        # Web search settings
        self.search_engines = {
            'duckduckgo': 'https://duckduckgo.com/?q={}',
            'bing': 'https://www.bing.com/search?q={}',
            'startpage': 'https://www.startpage.com/sp/search?query={}'
        }
        
        # File operation limits for security
        self.max_file_size = 10 * 1024 * 1024  # 10MB
        self.allowed_extensions = {
            '.txt', '.md', '.json', '.csv', '.log', '.py', '.js', '.html', 
            '.css', '.xml', '.yaml', '.yml', '.ini', '.cfg', '.conf'
        }
        
    # Computer Interaction Methods
    
    async def take_screenshot(self, region: Optional[Tuple[int, int, int, int]] = None) -> str:
        """Take screenshot of screen or specific region"""
        try:
            if region:
                screenshot = pyautogui.screenshot(region=region)
            else:
                screenshot = pyautogui.screenshot()
            
            # Convert to base64 for transmission
            buffer = io.BytesIO()
            screenshot.save(buffer, format='PNG')
            image_data = base64.b64encode(buffer.getvalue()).decode()
            
            return image_data
            
        except Exception as e:
            raise Exception(f"Failed to take screenshot: {str(e)}")
    
    async def click_at_position(self, x: int, y: int, button: str = 'left', clicks: int = 1) -> bool:
        """Click at specific screen coordinates"""
        try:
            if button.lower() == 'left':
                pyautogui.click(x, y, clicks=clicks)
            elif button.lower() == 'right':
                pyautogui.rightClick(x, y)
            elif button.lower() == 'middle':
                pyautogui.middleClick(x, y)
            else:
                raise ValueError(f"Invalid button: {button}")
            
            return True
            
        except Exception as e:
            raise Exception(f"Failed to click at position ({x}, {y}): {str(e)}")
    
    async def type_text(self, text: str, interval: float = 0.01) -> bool:
        """Type text with specified interval between characters"""
        try:
            pyautogui.typewrite(text, interval=interval)
            return True
            
        except Exception as e:
            raise Exception(f"Failed to type text: {str(e)}")
    
    async def press_key(self, key: str, presses: int = 1) -> bool:
        """Press keyboard key(s)"""
        try:
            if '+' in key:
                # Handle key combinations like 'ctrl+c'
                keys = key.split('+')
                pyautogui.hotkey(*keys)
            else:
                pyautogui.press(key, presses=presses)
            
            return True
            
        except Exception as e:
            raise Exception(f"Failed to press key '{key}': {str(e)}")
    
    async def scroll(self, direction: str, clicks: int = 3) -> bool:
        """Scroll up or down"""
        try:
            if direction.lower() == 'up':
                pyautogui.scroll(clicks)
            elif direction.lower() == 'down':
                pyautogui.scroll(-clicks)
            else:
                raise ValueError(f"Invalid scroll direction: {direction}")
            
            return True
            
        except Exception as e:
            raise Exception(f"Failed to scroll {direction}: {str(e)}")
    
    async def drag_and_drop(self, start_x: int, start_y: int, end_x: int, end_y: int, duration: float = 1.0) -> bool:
        """Drag from start position to end position"""
        try:
            pyautogui.drag(end_x - start_x, end_y - start_y, duration=duration, button='left')
            return True
            
        except Exception as e:
            raise Exception(f"Failed to drag and drop: {str(e)}")
    
    # Web Search and Research
    
    async def web_search(self, query: str, engine: str = 'duckduckgo', max_results: int = 10) -> Dict[str, Any]:
        """Perform web search using privacy-focused search engines"""
        try:
            if engine not in self.search_engines:
                engine = 'duckduckgo'
            
            # Use DuckDuckGo Instant Answer API for privacy
            if engine == 'duckduckgo':
                return await self._duckduckgo_search(query, max_results)
            else:
                # For other engines, just return the search URL
                search_url = self.search_engines[engine].format(quote_plus(query))
                return {
                    'query': query,
                    'engine': engine,
                    'search_url': search_url,
                    'results': [],
                    'message': f'Search URL generated. Use open_url to search: {search_url}'
                }
                
        except Exception as e:
            raise Exception(f"Web search failed: {str(e)}")
    
    async def _duckduckgo_search(self, query: str, max_results: int) -> Dict[str, Any]:
        """Perform DuckDuckGo search using their API"""
        try:
            # DuckDuckGo Instant Answer API
            api_url = f"https://api.duckduckgo.com/?q={quote_plus(query)}&format=json&no_html=1&skip_disambig=1"
            
            response = requests.get(api_url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            results = []
            
            # Extract instant answer
            if data.get('Abstract'):
                results.append({
                    'title': data.get('Heading', 'Instant Answer'),
                    'snippet': data.get('Abstract'),
                    'url': data.get('AbstractURL', ''),
                    'type': 'instant_answer'
                })
            
            # Extract related topics
            for topic in data.get('RelatedTopics', [])[:max_results-len(results)]:
                if isinstance(topic, dict) and 'Text' in topic:
                    results.append({
                        'title': topic.get('Text', '').split(' - ')[0] if ' - ' in topic.get('Text', '') else 'Related Topic',
                        'snippet': topic.get('Text', ''),
                        'url': topic.get('FirstURL', ''),
                        'type': 'related_topic'
                    })
            
            return {
                'query': query,
                'engine': 'duckduckgo',
                'results': results,
                'total_results': len(results)
            }
            
        except Exception as e:
            # Fallback to search URL
            search_url = self.search_engines['duckduckgo'].format(quote_plus(query))
            return {
                'query': query,
                'engine': 'duckduckgo',
                'search_url': search_url,
                'results': [],
                'error': str(e),
                'message': f'API search failed, use this URL: {search_url}'
            }
    
    async def open_url(self, url: str) -> bool:
        """Open URL in default browser"""
        try:
            webbrowser.open(url)
            return True
            
        except Exception as e:
            raise Exception(f"Failed to open URL: {str(e)}")
    
    # File Operations
    
    async def read_file(self, file_path: str, encoding: str = 'utf-8') -> str:
        """Read text file content with security checks"""
        try:
            path = Path(file_path)
            
            # Security checks
            if not path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            
            if path.stat().st_size > self.max_file_size:
                raise ValueError(f"File too large: {path.stat().st_size} bytes")
            
            if path.suffix.lower() not in self.allowed_extensions:
                raise ValueError(f"File type not allowed: {path.suffix}")
            
            # Read file
            with open(path, 'r', encoding=encoding) as f:
                content = f.read()
            
            return content
            
        except Exception as e:
            raise Exception(f"Failed to read file '{file_path}': {str(e)}")
    
    async def write_file(self, file_path: str, content: str, encoding: str = 'utf-8') -> bool:
        """Write content to text file with security checks"""
        try:
            path = Path(file_path)
            
            # Security checks
            if path.suffix.lower() not in self.allowed_extensions:
                raise ValueError(f"File type not allowed: {path.suffix}")
            
            if len(content.encode(encoding)) > self.max_file_size:
                raise ValueError(f"Content too large: {len(content.encode(encoding))} bytes")
            
            # Create directory if it doesn't exist
            path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write file
            with open(path, 'w', encoding=encoding) as f:
                f.write(content)
            
            return True
            
        except Exception as e:
            raise Exception(f"Failed to write file '{file_path}': {str(e)}")
    
    async def list_directory(self, directory_path: str, include_hidden: bool = False) -> List[Dict[str, Any]]:
        """List directory contents with file information"""
        try:
            path = Path(directory_path)
            
            if not path.exists():
                raise FileNotFoundError(f"Directory not found: {directory_path}")
            
            if not path.is_dir():
                raise ValueError(f"Path is not a directory: {directory_path}")
            
            items = []
            
            for item in path.iterdir():
                # Skip hidden files unless requested
                if not include_hidden and item.name.startswith('.'):
                    continue
                
                try:
                    stat = item.stat()
                    items.append({
                        'name': item.name,
                        'path': str(item),
                        'type': 'directory' if item.is_dir() else 'file',
                        'size': stat.st_size if item.is_file() else None,
                        'modified': stat.st_mtime,
                        'extension': item.suffix if item.is_file() else None
                    })
                except (OSError, PermissionError):
                    # Skip items we can't access
                    continue
            
            # Sort by name
            items.sort(key=lambda x: x['name'].lower())
            
            return items
            
        except Exception as e:
            raise Exception(f"Failed to list directory '{directory_path}': {str(e)}")
    
    # Program Execution and System Interaction
    
    async def run_program(self, program_path: str, arguments: List[str] = None, working_dir: str = None) -> Dict[str, Any]:
        """Run external program with arguments"""
        try:
            if arguments is None:
                arguments = []
            
            # Security check - only allow certain safe programs
            safe_programs = {
                'notepad.exe', 'calc.exe', 'mspaint.exe', 'explorer.exe',
                'cmd.exe', 'powershell.exe', 'python.exe', 'node.exe'
            }
            
            program_name = Path(program_path).name.lower()
            if program_name not in safe_programs and not program_path.endswith(('.exe', '.bat', '.cmd')):
                raise ValueError(f"Program not allowed: {program_name}")
            
            # Run program
            process = subprocess.Popen(
                [program_path] + arguments,
                cwd=working_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=30  # 30 second timeout
            )
            
            stdout, stderr = process.communicate()
            
            return {
                'program': program_path,
                'arguments': arguments,
                'return_code': process.returncode,
                'stdout': stdout,
                'stderr': stderr,
                'success': process.returncode == 0
            }
            
        except subprocess.TimeoutExpired:
            process.kill()
            raise Exception(f"Program execution timed out: {program_path}")
        except Exception as e:
            raise Exception(f"Failed to run program '{program_path}': {str(e)}")
    
    async def get_system_info(self) -> Dict[str, Any]:
        """Get system information"""
        try:
            # CPU information
            cpu_info = {
                'count': psutil.cpu_count(),
                'usage_percent': psutil.cpu_percent(interval=1),
                'frequency': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None
            }
            
            # Memory information
            memory = psutil.virtual_memory()
            memory_info = {
                'total': memory.total,
                'available': memory.available,
                'used': memory.used,
                'percent': memory.percent
            }
            
            # Disk information
            disk = psutil.disk_usage('/')
            disk_info = {
                'total': disk.total,
                'used': disk.used,
                'free': disk.free,
                'percent': (disk.used / disk.total) * 100
            }
            
            # Network information
            network = psutil.net_io_counters()
            network_info = {
                'bytes_sent': network.bytes_sent,
                'bytes_recv': network.bytes_recv,
                'packets_sent': network.packets_sent,
                'packets_recv': network.packets_recv
            }
            
            return {
                'cpu': cpu_info,
                'memory': memory_info,
                'disk': disk_info,
                'network': network_info,
                'boot_time': psutil.boot_time()
            }
            
        except Exception as e:
            raise Exception(f"Failed to get system info: {str(e)}")
    
    async def get_running_processes(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get list of running processes"""
        try:
            processes = []
            
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    processes.append(proc.info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Sort by CPU usage
            processes.sort(key=lambda x: x.get('cpu_percent', 0), reverse=True)
            
            return processes[:limit]
            
        except Exception as e:
            raise Exception(f"Failed to get running processes: {str(e)}")
    
    # Window Management
    
    async def find_window(self, title_contains: str) -> Optional[Dict[str, Any]]:
        """Find window by title substring"""
        try:
            windows = pyautogui.getWindowsWithTitle(title_contains)
            
            if windows:
                window = windows[0]
                return {
                    'title': window.title,
                    'left': window.left,
                    'top': window.top,
                    'width': window.width,
                    'height': window.height,
                    'is_maximized': window.isMaximized,
                    'is_minimized': window.isMinimized,
                    'is_active': window.isActive
                }
            
            return None
            
        except Exception as e:
            raise Exception(f"Failed to find window: {str(e)}")
    
    async def activate_window(self, title_contains: str) -> bool:
        """Activate window by title substring"""
        try:
            windows = pyautogui.getWindowsWithTitle(title_contains)
            
            if windows:
                window = windows[0]
                window.activate()
                return True
            
            return False
            
        except Exception as e:
            raise Exception(f"Failed to activate window: {str(e)}")
    
    # Utility Methods
    
    async def wait(self, seconds: float) -> bool:
        """Wait for specified number of seconds"""
        try:
            time.sleep(seconds)
            return True
        except Exception as e:
            raise Exception(f"Failed to wait: {str(e)}")
    
    async def get_mouse_position(self) -> Tuple[int, int]:
        """Get current mouse position"""
        try:
            return pyautogui.position()
        except Exception as e:
            raise Exception(f"Failed to get mouse position: {str(e)}")
    
    async def get_screen_size(self) -> Tuple[int, int]:
        """Get screen resolution"""
        try:
            return pyautogui.size()
        except Exception as e:
            raise Exception(f"Failed to get screen size: {str(e)}")