"""
Advanced virtual assistant service for computer automation and web tasks
"""

import os
import json
import asyncio
import time
import base64
import io
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime
import logging
import requests
from urllib.parse import urljoin, urlparse
import csv

# Computer automation libraries
try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
    # Configure pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.1
except ImportError:
    PYAUTOGUI_AVAILABLE = False
    print("Warning: pyautogui not available. Install with: pip install pyautogui")

try:
    from playwright.async_api import async_playwright, Browser, Page
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("Warning: playwright not available. Install with: pip install playwright")

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False
    print("Warning: beautifulsoup4 not available. Install with: pip install beautifulsoup4")

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    print("Warning: pandas not available. Install with: pip install pandas")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AssistantService:
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None
        
        # Task tracking
        self.active_tasks: Dict[str, Dict] = {}
        self.task_history: List[Dict] = []
        
        # Performance stats
        self.performance_stats = {
            'web_searches': 0,
            'computer_actions': 0,
            'file_operations': 0,
            'automation_tasks': 0,
            'total_execution_time': 0,
            'success_rate': 0.0
        }
        
        # Web scraping settings
        self.scraping_settings = {
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'timeout': 30000,  # 30 seconds
            'wait_for_load': True,
            'javascript_enabled': True
        }
        
        # Computer automation settings
        self.automation_settings = {
            'screenshot_on_action': True,
            'action_delay': 0.5,
            'confidence_threshold': 0.8,
            'max_retries': 3
        }
        
        # Initialize browser if Playwright is available
        if PLAYWRIGHT_AVAILABLE:
            asyncio.create_task(self._initialize_browser())
    
    async def _initialize_browser(self):
        """Initialize Playwright browser for web automation"""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=True,
                args=['--no-sandbox', '--disable-dev-shm-usage']
            )
            
            # Create a default page
            self.page = await self.browser.new_page()
            await self.page.set_user_agent(self.scraping_settings['user_agent'])
            
            logger.info("Playwright browser initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize browser: {e}")
    
    async def web_search(self, 
                        query: str, 
                        max_results: int = 10,
                        safe_search: bool = True,
                        search_engine: str = "duckduckgo") -> Dict[str, Any]:
        """Perform web search using privacy-focused search engines"""
        
        start_time = time.time()
        
        try:
            results = []
            
            if search_engine.lower() == "duckduckgo":
                results = await self._search_duckduckgo(query, max_results, safe_search)
            elif search_engine.lower() == "searx":
                results = await self._search_searx(query, max_results, safe_search)
            else:
                # Fallback to DuckDuckGo
                results = await self._search_duckduckgo(query, max_results, safe_search)
            
            search_time = time.time() - start_time
            
            # Update performance stats
            self.performance_stats['web_searches'] += 1
            self.performance_stats['total_execution_time'] += search_time
            
            return {
                'query': query,
                'results': results,
                'total_results': len(results),
                'search_time': search_time,
                'search_engine': search_engine,
                'safe_search': safe_search
            }
            
        except Exception as e:
            logger.error(f"Web search failed: {e}")
            return {
                'query': query,
                'results': [],
                'total_results': 0,
                'search_time': time.time() - start_time,
                'error': str(e)
            }
    
    async def _search_duckduckgo(self, query: str, max_results: int, safe_search: bool) -> List[Dict]:
        """Search using DuckDuckGo API"""
        
        try:
            # Use DuckDuckGo Instant Answer API
            url = "https://api.duckduckgo.com/"
            params = {
                'q': query,
                'format': 'json',
                'no_html': '1',
                'skip_disambig': '1'
            }
            
            if safe_search:
                params['safe_search'] = 'strict'
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            # Process instant answer
            if data.get('Abstract'):
                results.append({
                    'title': data.get('Heading', 'DuckDuckGo Result'),
                    'url': data.get('AbstractURL', ''),
                    'snippet': data.get('Abstract', ''),
                    'source': 'duckduckgo_instant'
                })
            
            # Process related topics
            for topic in data.get('RelatedTopics', [])[:max_results-len(results)]:
                if isinstance(topic, dict) and 'Text' in topic:
                    results.append({
                        'title': topic.get('Text', '').split(' - ')[0] if ' - ' in topic.get('Text', '') else topic.get('Text', ''),
                        'url': topic.get('FirstURL', ''),
                        'snippet': topic.get('Text', ''),
                        'source': 'duckduckgo_related'
                    })
            
            # If no results from instant API, try HTML scraping (if Playwright available)
            if not results and PLAYWRIGHT_AVAILABLE and self.page:
                results = await self._scrape_duckduckgo_html(query, max_results)
            
            return results[:max_results]
            
        except Exception as e:
            logger.error(f"DuckDuckGo search failed: {e}")
            return []
    
    async def _scrape_duckduckgo_html(self, query: str, max_results: int) -> List[Dict]:
        """Scrape DuckDuckGo HTML results as fallback"""
        
        try:
            search_url = f"https://duckduckgo.com/html/?q={query}"
            
            await self.page.goto(search_url, wait_until='networkidle')
            
            # Extract search results
            results = []
            result_elements = await self.page.query_selector_all('.result')
            
            for element in result_elements[:max_results]:
                try:
                    title_element = await element.query_selector('.result__title a')
                    snippet_element = await element.query_selector('.result__snippet')
                    
                    if title_element and snippet_element:
                        title = await title_element.inner_text()
                        url = await title_element.get_attribute('href')
                        snippet = await snippet_element.inner_text()
                        
                        results.append({
                            'title': title.strip(),
                            'url': url,
                            'snippet': snippet.strip(),
                            'source': 'duckduckgo_html'
                        })
                        
                except Exception as e:
                    logger.warning(f"Failed to extract result element: {e}")
                    continue
            
            return results
            
        except Exception as e:
            logger.error(f"DuckDuckGo HTML scraping failed: {e}")
            return []
    
    async def _search_searx(self, query: str, max_results: int, safe_search: bool) -> List[Dict]:
        """Search using SearX instance (privacy-focused metasearch)"""
        
        try:
            # Use public SearX instance
            searx_url = "https://searx.be/search"
            params = {
                'q': query,
                'format': 'json',
                'categories': 'general'
            }
            
            if safe_search:
                params['safesearch'] = '2'
            
            response = requests.get(searx_url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            for result in data.get('results', [])[:max_results]:
                results.append({
                    'title': result.get('title', ''),
                    'url': result.get('url', ''),
                    'snippet': result.get('content', ''),
                    'source': 'searx'
                })
            
            return results
            
        except Exception as e:
            logger.error(f"SearX search failed: {e}")
            return []
    
    async def computer_action(self, 
                            action: str, 
                            parameters: Dict[str, Any],
                            agent_id: Optional[str] = None) -> Dict[str, Any]:
        """Perform computer interaction using pyautogui"""
        
        start_time = time.time()
        
        try:
            if not PYAUTOGUI_AVAILABLE:
                raise ImportError("PyAutoGUI not available")
            
            result = {}
            
            # Take screenshot before action if enabled
            if self.automation_settings['screenshot_on_action']:
                screenshot_before = pyautogui.screenshot()
                result['screenshot_before'] = self._image_to_base64(screenshot_before)
            
            # Perform the requested action
            if action == "click":
                x = parameters.get("x", 0)
                y = parameters.get("y", 0)
                button = parameters.get("button", "left")
                clicks = parameters.get("clicks", 1)
                
                pyautogui.click(x, y, clicks=clicks, button=button)
                result['action_performed'] = f"Clicked at ({x}, {y}) with {button} button, {clicks} times"
                
            elif action == "double_click":
                x = parameters.get("x", 0)
                y = parameters.get("y", 0)
                
                pyautogui.doubleClick(x, y)
                result['action_performed'] = f"Double-clicked at ({x}, {y})"
                
            elif action == "right_click":
                x = parameters.get("x", 0)
                y = parameters.get("y", 0)
                
                pyautogui.rightClick(x, y)
                result['action_performed'] = f"Right-clicked at ({x}, {y})"
                
            elif action == "drag":
                start_x = parameters.get("start_x", 0)
                start_y = parameters.get("start_y", 0)
                end_x = parameters.get("end_x", 0)
                end_y = parameters.get("end_y", 0)
                duration = parameters.get("duration", 1.0)
                
                pyautogui.drag(end_x - start_x, end_y - start_y, duration=duration)
                result['action_performed'] = f"Dragged from ({start_x}, {start_y}) to ({end_x}, {end_y})"
                
            elif action == "scroll":
                x = parameters.get("x", None)
                y = parameters.get("y", None)
                clicks = parameters.get("clicks", 3)
                
                if x is not None and y is not None:
                    pyautogui.scroll(clicks, x=x, y=y)
                else:
                    pyautogui.scroll(clicks)
                result['action_performed'] = f"Scrolled {clicks} clicks"
                
            elif action == "type":
                text = parameters.get("text", "")
                interval = parameters.get("interval", 0.0)
                
                pyautogui.typewrite(text, interval=interval)
                result['action_performed'] = f"Typed: '{text}'"
                
            elif action == "key":
                key = parameters.get("key", "")
                presses = parameters.get("presses", 1)
                interval = parameters.get("interval", 0.0)
                
                pyautogui.press(key, presses=presses, interval=interval)
                result['action_performed'] = f"Pressed key: '{key}' {presses} times"
                
            elif action == "hotkey":
                keys = parameters.get("keys", [])
                
                if keys:
                    pyautogui.hotkey(*keys)
                    result['action_performed'] = f"Pressed hotkey: {'+'.join(keys)}"
                else:
                    raise ValueError("No keys specified for hotkey")
                
            elif action == "screenshot":
                screenshot = pyautogui.screenshot()
                result['screenshot'] = self._image_to_base64(screenshot)
                result['action_performed'] = "Took screenshot"
                
            elif action == "find_image":
                image_path = parameters.get("image_path", "")
                confidence = parameters.get("confidence", self.automation_settings['confidence_threshold'])
                
                if not image_path or not Path(image_path).exists():
                    raise ValueError("Image file not found")
                
                location = pyautogui.locateOnScreen(image_path, confidence=confidence)
                if location:
                    center = pyautogui.center(location)
                    result['found'] = True
                    result['location'] = {'x': center.x, 'y': center.y, 'width': location.width, 'height': location.height}
                else:
                    result['found'] = False
                
                result['action_performed'] = f"Searched for image: {image_path}"
                
            elif action == "get_screen_size":
                size = pyautogui.size()
                result['screen_size'] = {'width': size.width, 'height': size.height}
                result['action_performed'] = "Retrieved screen size"
                
            elif action == "get_mouse_position":
                position = pyautogui.position()
                result['mouse_position'] = {'x': position.x, 'y': position.y}
                result['action_performed'] = "Retrieved mouse position"
                
            else:
                raise ValueError(f"Unknown action: {action}")
            
            # Take screenshot after action if enabled
            if self.automation_settings['screenshot_on_action'] and action != "screenshot":
                await asyncio.sleep(self.automation_settings['action_delay'])
                screenshot_after = pyautogui.screenshot()
                result['screenshot_after'] = self._image_to_base64(screenshot_after)
            
            execution_time = time.time() - start_time
            
            # Update performance stats
            self.performance_stats['computer_actions'] += 1
            self.performance_stats['total_execution_time'] += execution_time
            
            return {
                'success': True,
                'action': action,
                'parameters': parameters,
                'result': result,
                'execution_time': execution_time,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Computer action '{action}' failed: {e}")
            return {
                'success': False,
                'action': action,
                'parameters': parameters,
                'error': str(e),
                'execution_time': time.time() - start_time,
                'timestamp': datetime.now().isoformat()
            }
    
    def _image_to_base64(self, image) -> str:
        """Convert PIL Image to base64 string"""
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        image_data = base64.b64encode(buffer.getvalue()).decode()
        return image_data
    
    async def file_operations(self, 
                            operation: str, 
                            path: str,
                            content: Optional[str] = None,
                            destination: Optional[str] = None,
                            encoding: str = "utf-8") -> Dict[str, Any]:
        """Perform file system operations"""
        
        start_time = time.time()
        
        try:
            result = {}
            file_path = Path(path)
            
            if operation == "read":
                if not file_path.exists():
                    raise FileNotFoundError(f"File not found: {path}")
                
                if file_path.suffix.lower() in ['.txt', '.md', '.py', '.js', '.html', '.css', '.json', '.xml']:
                    # Text file
                    with open(file_path, 'r', encoding=encoding) as f:
                        content = f.read()
                    result['content'] = content
                    result['type'] = 'text'
                elif file_path.suffix.lower() in ['.csv']:
                    # CSV file
                    if PANDAS_AVAILABLE:
                        df = pd.read_csv(file_path)
                        result['content'] = df.to_dict('records')
                        result['type'] = 'csv'
                        result['rows'] = len(df)
                        result['columns'] = list(df.columns)
                    else:
                        with open(file_path, 'r', encoding=encoding) as f:
                            reader = csv.DictReader(f)
                            result['content'] = list(reader)
                            result['type'] = 'csv'
                else:
                    # Binary file
                    with open(file_path, 'rb') as f:
                        binary_content = f.read()
                    result['content'] = base64.b64encode(binary_content).decode()
                    result['type'] = 'binary'
                
                result['size'] = file_path.stat().st_size
                result['modified'] = datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                
            elif operation == "write":
                if content is None:
                    raise ValueError("Content is required for write operation")
                
                # Create parent directories if they don't exist
                file_path.parent.mkdir(parents=True, exist_ok=True)
                
                if isinstance(content, str):
                    with open(file_path, 'w', encoding=encoding) as f:
                        f.write(content)
                else:
                    # Assume binary content (base64 encoded)
                    binary_content = base64.b64decode(content)
                    with open(file_path, 'wb') as f:
                        f.write(binary_content)
                
                result['bytes_written'] = file_path.stat().st_size
                
            elif operation == "append":
                if content is None:
                    raise ValueError("Content is required for append operation")
                
                with open(file_path, 'a', encoding=encoding) as f:
                    f.write(content)
                
                result['bytes_written'] = len(content.encode(encoding))
                
            elif operation == "delete":
                if file_path.exists():
                    if file_path.is_file():
                        file_path.unlink()
                        result['deleted'] = 'file'
                    elif file_path.is_dir():
                        import shutil
                        shutil.rmtree(file_path)
                        result['deleted'] = 'directory'
                else:
                    raise FileNotFoundError(f"Path not found: {path}")
                
            elif operation == "copy":
                if destination is None:
                    raise ValueError("Destination is required for copy operation")
                
                import shutil
                dest_path = Path(destination)
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                
                if file_path.is_file():
                    shutil.copy2(file_path, dest_path)
                elif file_path.is_dir():
                    shutil.copytree(file_path, dest_path, dirs_exist_ok=True)
                
                result['copied_to'] = str(dest_path)
                
            elif operation == "move":
                if destination is None:
                    raise ValueError("Destination is required for move operation")
                
                import shutil
                dest_path = Path(destination)
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                
                shutil.move(str(file_path), str(dest_path))
                result['moved_to'] = str(dest_path)
                
            elif operation == "list":
                if file_path.is_dir():
                    items = []
                    for item in file_path.iterdir():
                        stat = item.stat()
                        items.append({
                            'name': item.name,
                            'path': str(item),
                            'type': 'directory' if item.is_dir() else 'file',
                            'size': stat.st_size if item.is_file() else None,
                            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
                        })
                    result['items'] = items
                    result['count'] = len(items)
                else:
                    raise ValueError("Path is not a directory")
                
            elif operation == "info":
                if file_path.exists():
                    stat = file_path.stat()
                    result['info'] = {
                        'name': file_path.name,
                        'path': str(file_path),
                        'type': 'directory' if file_path.is_dir() else 'file',
                        'size': stat.st_size if file_path.is_file() else None,
                        'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                        'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        'accessed': datetime.fromtimestamp(stat.st_atime).isoformat()
                    }
                else:
                    raise FileNotFoundError(f"Path not found: {path}")
                
            else:
                raise ValueError(f"Unknown operation: {operation}")
            
            execution_time = time.time() - start_time
            
            # Update performance stats
            self.performance_stats['file_operations'] += 1
            self.performance_stats['total_execution_time'] += execution_time
            
            return {
                'success': True,
                'operation': operation,
                'path': path,
                'result': result,
                'execution_time': execution_time,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"File operation '{operation}' failed: {e}")
            return {
                'success': False,
                'operation': operation,
                'path': path,
                'error': str(e),
                'execution_time': time.time() - start_time,
                'timestamp': datetime.now().isoformat()
            }    
  
  async def web_scraping(self, 
                          url: str, 
                          selectors: Optional[Dict[str, str]] = None,
                          wait_for: Optional[str] = None,
                          screenshot: bool = False) -> Dict[str, Any]:
        """Scrape web page content using Playwright"""
        
        start_time = time.time()
        
        try:
            if not PLAYWRIGHT_AVAILABLE or not self.page:
                raise ImportError("Playwright not available or browser not initialized")
            
            # Navigate to URL
            await self.page.goto(url, wait_until='networkidle', timeout=self.scraping_settings['timeout'])
            
            # Wait for specific element if specified
            if wait_for:
                await self.page.wait_for_selector(wait_for, timeout=10000)
            
            result = {
                'url': url,
                'title': await self.page.title(),
                'content': {}
            }
            
            # Extract content using selectors
            if selectors:
                for key, selector in selectors.items():
                    try:
                        elements = await self.page.query_selector_all(selector)
                        if elements:
                            if len(elements) == 1:
                                # Single element
                                result['content'][key] = await elements[0].inner_text()
                            else:
                                # Multiple elements
                                result['content'][key] = [await elem.inner_text() for elem in elements]
                        else:
                            result['content'][key] = None
                    except Exception as e:
                        logger.warning(f"Failed to extract selector '{selector}': {e}")
                        result['content'][key] = None
            else:
                # Extract all text content
                result['content']['text'] = await self.page.inner_text('body')
            
            # Take screenshot if requested
            if screenshot:
                screenshot_bytes = await self.page.screenshot(full_page=True)
                result['screenshot'] = base64.b64encode(screenshot_bytes).decode()
            
            execution_time = time.time() - start_time
            
            return {
                'success': True,
                'result': result,
                'execution_time': execution_time,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Web scraping failed for {url}: {e}")
            return {
                'success': False,
                'url': url,
                'error': str(e),
                'execution_time': time.time() - start_time,
                'timestamp': datetime.now().isoformat()
            }
    
    async def browser_automation(self, 
                                actions: List[Dict[str, Any]],
                                url: Optional[str] = None) -> Dict[str, Any]:
        """Perform browser automation tasks"""
        
        start_time = time.time()
        
        try:
            if not PLAYWRIGHT_AVAILABLE or not self.page:
                raise ImportError("Playwright not available or browser not initialized")
            
            results = []
            
            # Navigate to URL if provided
            if url:
                await self.page.goto(url, wait_until='networkidle')
                results.append({'action': 'navigate', 'url': url, 'success': True})
            
            # Execute actions
            for i, action in enumerate(actions):
                try:
                    action_type = action.get('type', '')
                    
                    if action_type == 'click':
                        selector = action.get('selector', '')
                        await self.page.click(selector)
                        results.append({'action': 'click', 'selector': selector, 'success': True})
                        
                    elif action_type == 'type':
                        selector = action.get('selector', '')
                        text = action.get('text', '')
                        await self.page.fill(selector, text)
                        results.append({'action': 'type', 'selector': selector, 'text': text, 'success': True})
                        
                    elif action_type == 'wait':
                        selector = action.get('selector', '')
                        timeout = action.get('timeout', 5000)
                        await self.page.wait_for_selector(selector, timeout=timeout)
                        results.append({'action': 'wait', 'selector': selector, 'success': True})
                        
                    elif action_type == 'scroll':
                        direction = action.get('direction', 'down')
                        amount = action.get('amount', 500)
                        
                        if direction == 'down':
                            await self.page.evaluate(f'window.scrollBy(0, {amount})')
                        elif direction == 'up':
                            await self.page.evaluate(f'window.scrollBy(0, -{amount})')
                        
                        results.append({'action': 'scroll', 'direction': direction, 'amount': amount, 'success': True})
                        
                    elif action_type == 'screenshot':
                        screenshot_bytes = await self.page.screenshot()
                        screenshot_b64 = base64.b64encode(screenshot_bytes).decode()
                        results.append({'action': 'screenshot', 'screenshot': screenshot_b64, 'success': True})
                        
                    elif action_type == 'extract':
                        selector = action.get('selector', '')
                        attribute = action.get('attribute', 'text')
                        
                        elements = await self.page.query_selector_all(selector)
                        extracted_data = []
                        
                        for element in elements:
                            if attribute == 'text':
                                data = await element.inner_text()
                            else:
                                data = await element.get_attribute(attribute)
                            extracted_data.append(data)
                        
                        results.append({'action': 'extract', 'selector': selector, 'data': extracted_data, 'success': True})
                        
                    else:
                        results.append({'action': action_type, 'success': False, 'error': 'Unknown action type'})
                    
                    # Small delay between actions
                    await asyncio.sleep(0.5)
                    
                except Exception as e:
                    logger.error(f"Browser action {i} failed: {e}")
                    results.append({'action': action_type, 'success': False, 'error': str(e)})
            
            execution_time = time.time() - start_time
            
            return {
                'success': True,
                'results': results,
                'execution_time': execution_time,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Browser automation failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'execution_time': time.time() - start_time,
                'timestamp': datetime.now().isoformat()
            }
    
    async def run_program(self, 
                         program: str, 
                         args: Optional[List[str]] = None,
                         working_directory: Optional[str] = None,
                         timeout: int = 30) -> Dict[str, Any]:
        """Run a program or command"""
        
        start_time = time.time()
        
        try:
            # Build command
            cmd = [program]
            if args:
                cmd.extend(args)
            
            # Set working directory
            cwd = working_directory if working_directory else None
            
            # Run command
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), 
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                raise TimeoutError(f"Program execution timed out after {timeout} seconds")
            
            execution_time = time.time() - start_time
            
            return {
                'success': True,
                'program': program,
                'args': args or [],
                'return_code': process.returncode,
                'stdout': stdout.decode('utf-8', errors='ignore'),
                'stderr': stderr.decode('utf-8', errors='ignore'),
                'execution_time': execution_time,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Program execution failed: {e}")
            return {
                'success': False,
                'program': program,
                'args': args or [],
                'error': str(e),
                'execution_time': time.time() - start_time,
                'timestamp': datetime.now().isoformat()
            }
    
    async def data_analysis(self, 
                          data_source: str,
                          analysis_type: str = "summary",
                          parameters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Perform data analysis on files or datasets"""
        
        start_time = time.time()
        
        try:
            if not PANDAS_AVAILABLE:
                raise ImportError("Pandas not available for data analysis")
            
            # Load data
            data_path = Path(data_source)
            if not data_path.exists():
                raise FileNotFoundError(f"Data source not found: {data_source}")
            
            # Read data based on file type
            if data_path.suffix.lower() == '.csv':
                df = pd.read_csv(data_path)
            elif data_path.suffix.lower() in ['.xlsx', '.xls']:
                df = pd.read_excel(data_path)
            elif data_path.suffix.lower() == '.json':
                df = pd.read_json(data_path)
            else:
                raise ValueError(f"Unsupported file format: {data_path.suffix}")
            
            result = {
                'data_source': data_source,
                'analysis_type': analysis_type,
                'shape': df.shape,
                'columns': list(df.columns)
            }
            
            # Perform analysis based on type
            if analysis_type == "summary":
                result['summary'] = {
                    'describe': df.describe().to_dict(),
                    'info': {
                        'dtypes': df.dtypes.to_dict(),
                        'null_counts': df.isnull().sum().to_dict(),
                        'memory_usage': df.memory_usage(deep=True).to_dict()
                    }
                }
                
            elif analysis_type == "correlation":
                numeric_df = df.select_dtypes(include=[np.number])
                if not numeric_df.empty:
                    result['correlation'] = numeric_df.corr().to_dict()
                else:
                    result['correlation'] = "No numeric columns found"
                    
            elif analysis_type == "groupby":
                group_column = parameters.get('group_column') if parameters else None
                agg_column = parameters.get('agg_column') if parameters else None
                agg_function = parameters.get('agg_function', 'mean') if parameters else 'mean'
                
                if group_column and agg_column:
                    if group_column in df.columns and agg_column in df.columns:
                        grouped = df.groupby(group_column)[agg_column].agg(agg_function)
                        result['groupby'] = grouped.to_dict()
                    else:
                        result['groupby'] = "Specified columns not found"
                else:
                    result['groupby'] = "Group column and aggregation column required"
                    
            elif analysis_type == "filter":
                filter_condition = parameters.get('condition') if parameters else None
                
                if filter_condition:
                    try:
                        filtered_df = df.query(filter_condition)
                        result['filtered_data'] = {
                            'shape': filtered_df.shape,
                            'sample': filtered_df.head().to_dict('records')
                        }
                    except Exception as e:
                        result['filtered_data'] = f"Filter error: {str(e)}"
                else:
                    result['filtered_data'] = "Filter condition required"
                    
            else:
                raise ValueError(f"Unknown analysis type: {analysis_type}")
            
            execution_time = time.time() - start_time
            
            return {
                'success': True,
                'result': result,
                'execution_time': execution_time,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Data analysis failed: {e}")
            return {
                'success': False,
                'data_source': data_source,
                'analysis_type': analysis_type,
                'error': str(e),
                'execution_time': time.time() - start_time,
                'timestamp': datetime.now().isoformat()
            }
    
    async def stock_analysis(self, 
                           symbols: List[str], 
                           analysis_type: str = "basic") -> Dict[str, Any]:
        """Analyze stock market data (placeholder implementation)"""
        
        start_time = time.time()
        
        try:
            # This is a placeholder implementation
            # In a real implementation, this would integrate with financial APIs
            
            results = {}
            
            for symbol in symbols:
                # Simulate stock analysis
                results[symbol] = {
                    'symbol': symbol,
                    'current_price': 150.00 + hash(symbol) % 100,  # Simulated price
                    'change': (hash(symbol) % 20) - 10,  # Simulated change
                    'volume': 1000000 + hash(symbol) % 500000,  # Simulated volume
                    'analysis': {
                        'recommendation': 'Hold',  # Placeholder
                        'risk_level': 'Medium',
                        'confidence': 0.75
                    }
                }
            
            execution_time = time.time() - start_time
            
            return {
                'success': True,
                'symbols': symbols,
                'analysis_type': analysis_type,
                'results': results,
                'execution_time': execution_time,
                'timestamp': datetime.now().isoformat(),
                'note': 'This is a placeholder implementation. Real stock data integration needed.'
            }
            
        except Exception as e:
            logger.error(f"Stock analysis failed: {e}")
            return {
                'success': False,
                'symbols': symbols,
                'error': str(e),
                'execution_time': time.time() - start_time,
                'timestamp': datetime.now().isoformat()
            }
    
    async def shopping_assistance(self, 
                                query: str, 
                                budget: Optional[float] = None,
                                category: Optional[str] = None) -> Dict[str, Any]:
        """Provide shopping assistance with product search and comparison"""
        
        start_time = time.time()
        
        try:
            # This would integrate with shopping APIs or scrape e-commerce sites
            # For now, provide a placeholder implementation
            
            products = [
                {
                    'name': f'Product for "{query}" - Option 1',
                    'price': 29.99,
                    'rating': 4.5,
                    'reviews': 150,
                    'url': 'https://example-store.com/product1',
                    'image': 'https://example-store.com/image1.jpg',
                    'description': f'High-quality {query} with excellent features',
                    'in_budget': budget is None or 29.99 <= budget
                },
                {
                    'name': f'Product for "{query}" - Option 2',
                    'price': 49.99,
                    'rating': 4.8,
                    'reviews': 300,
                    'url': 'https://example-store.com/product2',
                    'image': 'https://example-store.com/image2.jpg',
                    'description': f'Premium {query} with advanced features',
                    'in_budget': budget is None or 49.99 <= budget
                }
            ]
            
            # Filter by budget if specified
            if budget:
                products = [p for p in products if p['price'] <= budget]
            
            execution_time = time.time() - start_time
            
            return {
                'success': True,
                'query': query,
                'budget': budget,
                'category': category,
                'products': products,
                'total_found': len(products),
                'execution_time': execution_time,
                'timestamp': datetime.now().isoformat(),
                'note': 'This is a placeholder implementation. Real shopping API integration needed.'
            }
            
        except Exception as e:
            logger.error(f"Shopping assistance failed: {e}")
            return {
                'success': False,
                'query': query,
                'error': str(e),
                'execution_time': time.time() - start_time,
                'timestamp': datetime.now().isoformat()
            }
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Get available assistant capabilities"""
        
        return {
            'web_search': {
                'available': True,
                'engines': ['duckduckgo', 'searx'],
                'features': ['safe_search', 'result_filtering', 'privacy_focused']
            },
            'computer_automation': {
                'available': PYAUTOGUI_AVAILABLE,
                'actions': ['click', 'type', 'key', 'screenshot', 'drag', 'scroll', 'hotkey', 'find_image'],
                'features': ['screenshot_capture', 'image_recognition', 'multi_monitor']
            },
            'web_scraping': {
                'available': PLAYWRIGHT_AVAILABLE,
                'features': ['javascript_rendering', 'screenshot_capture', 'element_selection', 'form_automation']
            },
            'file_operations': {
                'available': True,
                'operations': ['read', 'write', 'copy', 'move', 'delete', 'list', 'info'],
                'formats': ['text', 'csv', 'json', 'binary']
            },
            'data_analysis': {
                'available': PANDAS_AVAILABLE,
                'types': ['summary', 'correlation', 'groupby', 'filter'],
                'formats': ['csv', 'excel', 'json']
            },
            'program_execution': {
                'available': True,
                'features': ['timeout_control', 'output_capture', 'working_directory']
            }
        }
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get assistant performance statistics"""
        
        total_operations = sum([
            self.performance_stats['web_searches'],
            self.performance_stats['computer_actions'],
            self.performance_stats['file_operations'],
            self.performance_stats['automation_tasks']
        ])
        
        if total_operations > 0:
            self.performance_stats['success_rate'] = (
                (total_operations - len([t for t in self.task_history if not t.get('success', True)])) / 
                total_operations * 100
            )
        
        return {
            **self.performance_stats,
            'total_operations': total_operations,
            'active_tasks': len(self.active_tasks),
            'task_history_count': len(self.task_history),
            'capabilities': {
                'pyautogui_available': PYAUTOGUI_AVAILABLE,
                'playwright_available': PLAYWRIGHT_AVAILABLE,
                'pandas_available': PANDAS_AVAILABLE,
                'bs4_available': BS4_AVAILABLE
            }
        }
    
    async def cleanup(self):
        """Clean up resources"""
        try:
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")

# Global assistant service instance
assistant_service = AssistantService()

def get_assistant_service() -> AssistantService:
    """Get the global assistant service instance"""
    return assistant_service