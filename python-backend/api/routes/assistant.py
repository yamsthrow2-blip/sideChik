"""
API routes for virtual assistant tools
Provides endpoints for computer automation and interaction
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Tuple, Any
import base64
from services.assistant_tools import AssistantTools

router = APIRouter(tags=["assistant"])

# Initialize assistant tools
assistant_tools = AssistantTools()

# Request/Response Models

class ScreenshotRequest(BaseModel):
    region: Optional[Tuple[int, int, int, int]] = None

class ClickRequest(BaseModel):
    x: int = Field(..., description="X coordinate")
    y: int = Field(..., description="Y coordinate") 
    button: str = Field(default="left", description="Mouse button (left, right, middle)")
    clicks: int = Field(default=1, description="Number of clicks")

class TypeTextRequest(BaseModel):
    text: str = Field(..., description="Text to type")
    interval: float = Field(default=0.01, description="Interval between characters")

class KeyPressRequest(BaseModel):
    key: str = Field(..., description="Key or key combination to press")
    presses: int = Field(default=1, description="Number of times to press")

class ScrollRequest(BaseModel):
    direction: str = Field(..., description="Scroll direction (up, down)")
    clicks: int = Field(default=3, description="Number of scroll clicks")

class DragDropRequest(BaseModel):
    start_x: int = Field(..., description="Start X coordinate")
    start_y: int = Field(..., description="Start Y coordinate")
    end_x: int = Field(..., description="End X coordinate")
    end_y: int = Field(..., description="End Y coordinate")
    duration: float = Field(default=1.0, description="Duration of drag in seconds")

class WebSearchRequest(BaseModel):
    query: str = Field(..., description="Search query")
    engine: str = Field(default="duckduckgo", description="Search engine")
    max_results: int = Field(default=10, description="Maximum number of results")

class OpenUrlRequest(BaseModel):
    url: str = Field(..., description="URL to open")

class ReadFileRequest(BaseModel):
    file_path: str = Field(..., description="Path to file to read")
    encoding: str = Field(default="utf-8", description="File encoding")

class WriteFileRequest(BaseModel):
    file_path: str = Field(..., description="Path to file to write")
    content: str = Field(..., description="Content to write")
    encoding: str = Field(default="utf-8", description="File encoding")

class ListDirectoryRequest(BaseModel):
    directory_path: str = Field(..., description="Directory path to list")
    include_hidden: bool = Field(default=False, description="Include hidden files")

class RunProgramRequest(BaseModel):
    program_path: str = Field(..., description="Path to program to run")
    arguments: Optional[List[str]] = Field(default=None, description="Program arguments")
    working_dir: Optional[str] = Field(default=None, description="Working directory")

class FindWindowRequest(BaseModel):
    title_contains: str = Field(..., description="Window title substring to search for")

class ActivateWindowRequest(BaseModel):
    title_contains: str = Field(..., description="Window title substring to activate")

class WaitRequest(BaseModel):
    seconds: float = Field(..., description="Number of seconds to wait")

# Computer Interaction Endpoints

@router.post("/screenshot")
async def take_screenshot(request: ScreenshotRequest):
    """Take screenshot of screen or specific region"""
    try:
        image_data = await assistant_tools.take_screenshot(request.region)
        return {
            "success": True,
            "image_data": image_data,
            "region": request.region
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/click")
async def click_at_position(request: ClickRequest):
    """Click at specific screen coordinates"""
    try:
        success = await assistant_tools.click_at_position(
            request.x, request.y, request.button, request.clicks
        )
        return {
            "success": success,
            "position": {"x": request.x, "y": request.y},
            "button": request.button,
            "clicks": request.clicks
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/type")
async def type_text(request: TypeTextRequest):
    """Type text with specified interval"""
    try:
        success = await assistant_tools.type_text(request.text, request.interval)
        return {
            "success": success,
            "text": request.text,
            "interval": request.interval
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/key")
async def press_key(request: KeyPressRequest):
    """Press keyboard key(s)"""
    try:
        success = await assistant_tools.press_key(request.key, request.presses)
        return {
            "success": success,
            "key": request.key,
            "presses": request.presses
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/scroll")
async def scroll(request: ScrollRequest):
    """Scroll up or down"""
    try:
        success = await assistant_tools.scroll(request.direction, request.clicks)
        return {
            "success": success,
            "direction": request.direction,
            "clicks": request.clicks
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/drag")
async def drag_and_drop(request: DragDropRequest):
    """Drag from start position to end position"""
    try:
        success = await assistant_tools.drag_and_drop(
            request.start_x, request.start_y, 
            request.end_x, request.end_y, 
            request.duration
        )
        return {
            "success": success,
            "start": {"x": request.start_x, "y": request.start_y},
            "end": {"x": request.end_x, "y": request.end_y},
            "duration": request.duration
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Web Search and Research Endpoints

@router.post("/search")
async def web_search(request: WebSearchRequest):
    """Perform web search using privacy-focused search engines"""
    try:
        results = await assistant_tools.web_search(
            request.query, request.engine, request.max_results
        )
        return {
            "success": True,
            **results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/open-url")
async def open_url(request: OpenUrlRequest):
    """Open URL in default browser"""
    try:
        success = await assistant_tools.open_url(request.url)
        return {
            "success": success,
            "url": request.url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# File Operations Endpoints

@router.post("/read-file")
async def read_file(request: ReadFileRequest):
    """Read text file content with security checks"""
    try:
        content = await assistant_tools.read_file(request.file_path, request.encoding)
        return {
            "success": True,
            "file_path": request.file_path,
            "content": content,
            "encoding": request.encoding
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/write-file")
async def write_file(request: WriteFileRequest):
    """Write content to text file with security checks"""
    try:
        success = await assistant_tools.write_file(
            request.file_path, request.content, request.encoding
        )
        return {
            "success": success,
            "file_path": request.file_path,
            "encoding": request.encoding
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/list-directory")
async def list_directory(request: ListDirectoryRequest):
    """List directory contents with file information"""
    try:
        items = await assistant_tools.list_directory(
            request.directory_path, request.include_hidden
        )
        return {
            "success": True,
            "directory_path": request.directory_path,
            "items": items,
            "count": len(items)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Program Execution and System Endpoints

@router.post("/run-program")
async def run_program(request: RunProgramRequest):
    """Run external program with arguments"""
    try:
        result = await assistant_tools.run_program(
            request.program_path, request.arguments, request.working_dir
        )
        return {
            "success": True,
            **result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/system-info")
async def get_system_info():
    """Get system information"""
    try:
        info = await assistant_tools.get_system_info()
        return {
            "success": True,
            **info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/processes")
async def get_running_processes(limit: int = 20):
    """Get list of running processes"""
    try:
        processes = await assistant_tools.get_running_processes(limit)
        return {
            "success": True,
            "processes": processes,
            "count": len(processes)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Window Management Endpoints

@router.post("/find-window")
async def find_window(request: FindWindowRequest):
    """Find window by title substring"""
    try:
        window_info = await assistant_tools.find_window(request.title_contains)
        return {
            "success": True,
            "found": window_info is not None,
            "window": window_info,
            "search_term": request.title_contains
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/activate-window")
async def activate_window(request: ActivateWindowRequest):
    """Activate window by title substring"""
    try:
        success = await assistant_tools.activate_window(request.title_contains)
        return {
            "success": success,
            "activated": success,
            "search_term": request.title_contains
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Utility Endpoints

@router.post("/wait")
async def wait(request: WaitRequest):
    """Wait for specified number of seconds"""
    try:
        success = await assistant_tools.wait(request.seconds)
        return {
            "success": success,
            "waited_seconds": request.seconds
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/mouse-position")
async def get_mouse_position():
    """Get current mouse position"""
    try:
        x, y = await assistant_tools.get_mouse_position()
        return {
            "success": True,
            "position": {"x": x, "y": y}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/screen-size")
async def get_screen_size():
    """Get screen resolution"""
    try:
        width, height = await assistant_tools.get_screen_size()
        return {
            "success": True,
            "size": {"width": width, "height": height}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))