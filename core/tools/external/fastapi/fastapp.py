#!/usr/bin/env python3
"""
Enhanced FastAPI Service - Config-driven, callable FastAPI service
Provides flexible HTTP API with configurable endpoints, storage backends, and server management
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any, Optional, List, Union, Callable, Type
from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from collections import defaultdict
import threading

# Import FastAPI logging wrapper
from core.tools.external.fastapi.fastlog import fastapi_logger, log_request, log_error, log_tool_execution
import time

# Global rate limiting storage
_rate_limit_storage = defaultdict(list)
_rate_limit_lock = threading.Lock()

# Security scheme
security = HTTPBearer(auto_error=False)



# Pydantic Models for Type Safety
class DataPayload(BaseModel):
    """Generic data payload model"""
    content: Dict[str, Any] = Field(..., description="The data content")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Optional metadata")
    timestamp: Optional[float] = Field(None, description="Timestamp of the data")

class DataResponse(BaseModel):
    """Generic data response model"""
    status: str = Field(..., description="Response status")
    key: str = Field(..., description="Data key")
    data: Optional[Dict[str, Any]] = Field(None, description="The data content")
    timestamp: float = Field(default_factory=time.time, description="Response timestamp")

class HealthResponse(BaseModel):
    """Health check response model"""
    status: str = Field(..., description="Service status")
    service: str = Field(..., description="Service name")
    version: str = Field(..., description="Service version")
    storage: Dict[str, Any] = Field(..., description="Storage information")
    timestamp: float = Field(default_factory=time.time, description="Health check timestamp")

class KeysResponse(BaseModel):
    """Keys listing response model"""
    keys: List[str] = Field(..., description="List of available keys")
    count: int = Field(..., description="Number of keys")
    timestamp: float = Field(default_factory=time.time, description="Response timestamp")

class ErrorResponse(BaseModel):
    """Error response model"""
    error: str = Field(..., description="Error type")
    detail: str = Field(..., description="Error details")
    timestamp: float = Field(default_factory=time.time, description="Error timestamp")

@dataclass
class AuthConfig:
    """Authentication configuration"""
    enabled: bool = False
    tokens: List[str] = field(default_factory=list)
    header_name: str = "Authorization"
    token_prefix: str = "Bearer"

@dataclass
class RateLimitConfig:
    """Rate limiting configuration"""
    enabled: bool = False
    requests_per_minute: int = 60
    window_size: int = 60  # seconds
    burst_limit: int = 10  # burst requests allowed

@dataclass
class ServerConfig:
    """Server configuration"""
    host: str = "localhost"
    port: int = 8000
    reload: bool = False
    log_level: str = "info"
    access_log: bool = True

@dataclass
class CORSConfig:
    """CORS configuration"""
    allow_origins: List[str] = field(default_factory=lambda: ["*"])
    allow_credentials: bool = True
    allow_methods: List[str] = field(default_factory=lambda: ["*"])
    allow_headers: List[str] = field(default_factory=lambda: ["*"])

@dataclass
class StorageConfig:
    """Storage configuration"""
    type: str = "file"  # "file", "memory", "database"
    path: Optional[str] = None
    format: str = "json"
    encoding: str = "utf-8"

@dataclass
class EndpointConfig:
    """Endpoint configuration"""
    enabled: bool = True
    path: str = ""
    methods: List[str] = field(default_factory=lambda: ["GET"])
    auth_required: bool = False
    rate_limit: Optional[int] = None
    request_model: Optional[Type[BaseModel]] = None
    response_model: Optional[Type[BaseModel]] = None

@dataclass
class FastAPIConfig:
    """Complete FastAPI service configuration"""
    server: ServerConfig = field(default_factory=ServerConfig)
    cors: CORSConfig = field(default_factory=CORSConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    auth: AuthConfig = field(default_factory=AuthConfig)
    rate_limit: RateLimitConfig = field(default_factory=RateLimitConfig)
    endpoints: Dict[str, EndpointConfig] = field(default_factory=dict)
    custom_middleware: List[Dict[str, Any]] = field(default_factory=list)
    error_handling: Dict[str, Any] = field(default_factory=dict)

# Authentication and Rate Limiting Functions
async def verify_token(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security), 
                      auth_config: Optional[AuthConfig] = None) -> bool:
    """Verify authentication token"""
    if not auth_config or not auth_config.enabled:
        return True  # No auth required
    
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    if token not in auth_config.tokens:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid token",
        )
    
    return True

def check_rate_limit(client_id: str, rate_limit_config: RateLimitConfig) -> bool:
    """Check rate limit for client"""
    if not rate_limit_config.enabled:
        return True  # No rate limiting
    
    current_time = time.monotonic()
    
    with _rate_limit_lock:
        # Clean old entries
        _rate_limit_storage[client_id] = [
            req_time for req_time in _rate_limit_storage[client_id]
            if current_time - req_time < rate_limit_config.window_size
        ]
        
        # Check if limit exceeded
        if len(_rate_limit_storage[client_id]) >= rate_limit_config.requests_per_minute:
            return False
        
        # Add current request
        _rate_limit_storage[client_id].append(current_time)
        return True

def get_client_id(request: Request) -> str:
    """Get client identifier for rate limiting"""
    # Use IP address as client ID
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

class DataStore:
    """Abstract data store interface"""
    
    def __init__(self, config: StorageConfig):
        self.config = config
        self._setup_storage()
    
    def _setup_storage(self):
        """Setup storage backend"""
        if self.config.type == "file":
            self._setup_file_storage()
        elif self.config.type == "memory":
            self._setup_memory_storage()
        else:
            raise ValueError(f"Unsupported storage type: {self.config.type}")
    
    def _setup_file_storage(self):
        """Setup file-based storage"""
        if self.config.path:
            self.data_dir = Path(self.config.path)
        else:
            self.data_dir = Path(__file__).parent / "data"
        
        self.data_dir.mkdir(parents=True, exist_ok=True)
        fastapi_logger.log_structured({
            "event_type": "storage_init",
            "storage_type": "file",
            "path": str(self.data_dir)
        })
    
    def _setup_memory_storage(self):
        """Setup in-memory storage"""
        self._memory_store = {}
        fastapi_logger.log_structured({
            "event_type": "storage_init",
            "storage_type": "memory"
        })
    
    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """Get data by key"""
        if self.config.type == "file":
            return self._get_from_file(key)
        elif self.config.type == "memory":
            return self._get_from_memory(key)
        return None
    
    def set(self, key: str, data: Dict[str, Any]) -> bool:
        """Set data by key"""
        if self.config.type == "file":
            return self._set_to_file(key, data)
        elif self.config.type == "memory":
            return self._set_to_memory(key, data)
        return False
    
    def delete(self, key: str) -> bool:
        """Delete data by key"""
        if self.config.type == "file":
            return self._delete_from_file(key)
        elif self.config.type == "memory":
            return self._delete_from_memory(key)
        return False
    
    def list_keys(self) -> List[str]:
        """List all available keys"""
        if self.config.type == "file":
            return self._list_file_keys()
        elif self.config.type == "memory":
            return list(self._memory_store.keys())
        return []
    
    def _get_from_file(self, key: str) -> Optional[Dict[str, Any]]:
        """Get data from file"""
        file_path = self.data_dir / f"{key}.{self.config.format}"
        if not file_path.exists():
            return None
        
        try:
            with open(file_path, "r", encoding=self.config.encoding) as f:
                if self.config.format == "json":
                    return json.load(f)
                else:
                    return {"content": f.read()}
        except Exception as e:
            fastapi_logger.log_error("FILE_READ", str(file_path), e, key=key)
            return None
    
    def _set_to_file(self, key: str, data: Dict[str, Any]) -> bool:
        """Set data to file"""
        file_path = self.data_dir / f"{key}.{self.config.format}"
        try:
            with open(file_path, "w", encoding=self.config.encoding) as f:
                if self.config.format == "json":
                    json.dump(data, f, indent=2, ensure_ascii=False)
                else:
                    f.write(str(data.get("content", data)))
            return True
        except Exception as e:
            fastapi_logger.log_error("FILE_WRITE", str(file_path), e, key=key)
            return False
    
    def _delete_from_file(self, key: str) -> bool:
        """Delete data from file"""
        file_path = self.data_dir / f"{key}.{self.config.format}"
        try:
            if file_path.exists():
                file_path.unlink()
                return True
            return False
        except Exception as e:
            fastapi_logger.log_error("FILE_DELETE", str(file_path), e, key=key)
            return False
    
    def _list_file_keys(self) -> List[str]:
        """List file keys"""
        try:
            pattern = f"*.{self.config.format}"
            files = list(self.data_dir.glob(pattern))
            return [f.stem for f in files]
        except Exception as e:
            fastapi_logger.log_error("FILE_LIST", "list_files", e)
            return []
    
    def _get_from_memory(self, key: str) -> Optional[Dict[str, Any]]:
        """Get data from memory"""
        return self._memory_store.get(key)
    
    def _set_to_memory(self, key: str, data: Dict[str, Any]) -> bool:
        """Set data to memory"""
        self._memory_store[key] = data
        return True
    
    def _delete_from_memory(self, key: str) -> bool:
        """Delete data from memory"""
        if key in self._memory_store:
            del self._memory_store[key]
            return True
        return False

class FastAPIService:
    """Configurable FastAPI service"""
    
    def __init__(self, config: Optional[FastAPIConfig] = None):
        self.config = config or FastAPIConfig()
        self.app: Optional[FastAPI] = None
        self.server: Optional[uvicorn.Server] = None
        self.data_store: Optional[DataStore] = None
        self._setup_default_endpoints()
        self._setup_service()
    
    def _setup_default_endpoints(self):
        """Setup default endpoint configurations"""
        if not self.config.endpoints:
            self.config.endpoints = {
                "data": EndpointConfig(
                    enabled=True,
                    path="/data/{key}",
                    methods=["GET", "POST", "DELETE"]
                ),
                "health": EndpointConfig(
                    enabled=True,
                    path="/health",
                    methods=["GET"]
                ),
                "keys": EndpointConfig(
                    enabled=True,
                    path="/keys",
                    methods=["GET"]
                )
            }
    
    def _setup_service(self):
        """Setup FastAPI application"""
        self.app = FastAPI(
            title="Enhanced FastAPI Service",
            description="Configurable FastAPI service with flexible storage and endpoints",
            version="2.0.0"
        )
        
        # Setup CORS
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=self.config.cors.allow_origins,
            allow_credentials=self.config.cors.allow_credentials,
            allow_methods=self.config.cors.allow_methods,
            allow_headers=self.config.cors.allow_headers,
        )
        
        # Setup data store
        self.data_store = DataStore(self.config.storage)
        
        # Register endpoints
        self._register_endpoints()
        
        # Setup error handlers
        self._setup_error_handlers()
    
    def _register_endpoints(self):
        """Register configured endpoints"""
        for endpoint_name, endpoint_config in self.config.endpoints.items():
            if not endpoint_config.enabled:
                continue
            
            if endpoint_name == "data":
                self._register_data_endpoints(endpoint_config)
            elif endpoint_name == "health":
                self._register_health_endpoint(endpoint_config)
            elif endpoint_name == "keys":
                self._register_keys_endpoint(endpoint_config)
    
    def _register_data_endpoints(self, config: EndpointConfig):
        """Register data endpoints"""
        
        if self.app is None or self.data_store is None:
            raise RuntimeError("FastAPI app or data store not initialized")
        
        app = self.app  # type: ignore
        data_store = self.data_store  # type: ignore
        
        # Create dependency functions for auth and rate limiting
        async def auth_dependency(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
            if config.auth_required:
                return await verify_token(credentials, self.config.auth)
            return True
        
        def rate_limit_dependency(request: Request):
            if config.rate_limit:
                client_id = get_client_id(request)
                rate_limit_config = RateLimitConfig(
                    enabled=True,
                    requests_per_minute=config.rate_limit,
                    window_size=60
                )
                if not check_rate_limit(client_id, rate_limit_config):
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Rate limit exceeded"
                    )
            return True
        
        @app.get("/data/{key}", response_model=DataResponse)
        async def get_data(
            key: str,
            request: Request,
            _: bool = Depends(auth_dependency),
            __: bool = Depends(rate_limit_dependency)
        ):
            """Get data by key"""
            try:
                data = data_store.get(key)
                if data is None:
                    raise HTTPException(status_code=404, detail=f"No data found for key '{key}'")
                return DataResponse(
                    status="success",
                    key=key,
                    data=data
                )
            except Exception as e:
                fastapi_logger.log_error("DATA_GET", f"/data/{{key}}", e, client_ip=request.client.host if request.client else None, key=key)
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.post("/data/{key}", response_model=DataResponse)
        async def post_data(
            key: str,
            payload: DataPayload,
            request: Request,
            _: bool = Depends(auth_dependency),
            __: bool = Depends(rate_limit_dependency)
        ):
            """Save data by key"""
            try:
                data = payload.content
                success = data_store.set(key, data)
                if not success:
                    raise HTTPException(status_code=500, detail="Failed to save data")
                return DataResponse(
                    status="success",
                    key=key,
                    data=data
                )
            except Exception as e:
                fastapi_logger.log_error("DATA_POST", f"/data/{{key}}", e, client_ip=request.client.host if request.client else None, key=key)
                raise HTTPException(status_code=400, detail=f"Invalid request: {str(e)}")
        
        @app.delete("/data/{key}", response_model=DataResponse)
        async def delete_data(
            key: str,
            request: Request,
            _: bool = Depends(auth_dependency),
            __: bool = Depends(rate_limit_dependency)
        ):
            """Delete data by key"""
            try:
                success = data_store.delete(key)
                if not success:
                    raise HTTPException(status_code=404, detail=f"No data found for key '{key}'")
                return DataResponse(
                    status="success",
                    key=key,
                    data={"action": "deleted"}
                )
            except Exception as e:
                fastapi_logger.log_error("DATA_DELETE", f"/data/{{key}}", e, client_ip=request.client.host if request.client else None, key=key)
                raise HTTPException(status_code=500, detail=str(e))
    
    def _register_health_endpoint(self, config: EndpointConfig):
        """Register health check endpoint"""
        
        if self.app is None:
            raise RuntimeError("FastAPI app not initialized")
        
        app = self.app  # type: ignore
        
        # Create dependency functions for auth and rate limiting
        async def auth_dependency(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
            if config.auth_required:
                return await verify_token(credentials, self.config.auth)
            return True
        
        def rate_limit_dependency(request: Request):
            if config.rate_limit:
                client_id = get_client_id(request)
                rate_limit_config = RateLimitConfig(
                    enabled=True,
                    requests_per_minute=config.rate_limit,
                    window_size=60
                )
                if not check_rate_limit(client_id, rate_limit_config):
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Rate limit exceeded"
                    )
            return True
        
        @app.get("/health", response_model=HealthResponse)
        async def health_check(
            request: Request,
            _: bool = Depends(auth_dependency),
            __: bool = Depends(rate_limit_dependency)
        ):
            """Health check endpoint"""
            return HealthResponse(
                status="healthy",
                service="Enhanced FastAPI Service",
                version="2.0.0",
                storage={
                    "type": self.config.storage.type,
                    "status": "connected"
                }
            )
    
    def _register_keys_endpoint(self, config: EndpointConfig):
        """Register keys listing endpoint"""
        
        if self.app is None or self.data_store is None:
            raise RuntimeError("FastAPI app or data store not initialized")
        
        app = self.app  # type: ignore
        data_store = self.data_store  # type: ignore
        
        # Create dependency functions for auth and rate limiting
        async def auth_dependency(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
            if config.auth_required:
                return await verify_token(credentials, self.config.auth)
            return True
        
        def rate_limit_dependency(request: Request):
            if config.rate_limit:
                client_id = get_client_id(request)
                rate_limit_config = RateLimitConfig(
                    enabled=True,
                    requests_per_minute=config.rate_limit,
                    window_size=60
                )
                if not check_rate_limit(client_id, rate_limit_config):
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Rate limit exceeded"
                    )
            return True
        
        @app.get("/keys", response_model=KeysResponse)
        async def list_keys(
            request: Request,
            _: bool = Depends(auth_dependency),
            __: bool = Depends(rate_limit_dependency)
        ):
            """List all available keys"""
            try:
                keys = data_store.list_keys()
                return KeysResponse(
                    keys=keys,
                    count=len(keys)
                )
            except Exception as e:
                fastapi_logger.log_error("KEYS_LIST", "/keys", e, client_ip=request.client.host if request.client else None)
                raise HTTPException(status_code=500, detail=str(e))
    
    def _setup_error_handlers(self):
        """Setup custom error handlers"""
        
        if self.app is None:
            raise RuntimeError("FastAPI app not initialized")
        
        app = self.app  # type: ignore
        
        @app.exception_handler(Exception)
        async def global_exception_handler(request: Request, exc: Exception):
            """Global exception handler"""
            fastapi_logger.log_error(request.method, request.url.path, exc, client_ip=request.client.host if request.client else None)
            error_response = ErrorResponse(
                error="Internal server error",
                detail=str(exc) if self.config.error_handling.get("show_details", False) else "An error occurred"
            )
            return JSONResponse(
                status_code=500,
                content=error_response.dict()
            )
    
    async def start_server(self, host: Optional[str] = None, port: Optional[int] = None):
        """Start the FastAPI server"""
        if self.app is None:
            raise RuntimeError("FastAPI app not initialized")
            
        server_host = host or self.config.server.host
        server_port = port or self.config.server.port
        
        config = uvicorn.Config(
            self.app,
            host=server_host,
            port=server_port,
            reload=self.config.server.reload,
            log_level=self.config.server.log_level,
            access_log=self.config.server.access_log
        )
        
        self.server = uvicorn.Server(config)
        fastapi_logger.log_structured({
            "event_type": "server_start",
            "message": f"Starting FastAPI server on {server_host}:{server_port}"
        })
        await self.server.serve()
    
    def stop_server(self):
        """Stop the FastAPI server"""
        if self.server:
            self.server.should_exit = True
            fastapi_logger.log_structured({
                "event_type": "server_stop",
                "message": "FastAPI server stopped"
            })
    
    def get_app(self) -> FastAPI:
        """Get the FastAPI application instance"""
        if self.app is None:
            raise RuntimeError("FastAPI app not initialized")
        return self.app
    
    def get_data_store(self) -> DataStore:
        """Get the data store instance"""
        if self.data_store is None:
            raise RuntimeError("Data store not initialized")
        return self.data_store
    
    def update_config(self, new_config: FastAPIConfig):
        """Update service configuration (requires restart)"""
        self.config = new_config
        fastapi_logger.log_structured({
            "event_type": "config_update",
            "message": "Configuration updated - restart required for changes to take effect"
        })

# Convenience functions for easy integration
def create_fastapi_service(config: Optional[Dict[str, Any]] = None) -> FastAPIService:
    """Create a FastAPI service from configuration dictionary"""
    if config:
        # Convert dict to FastAPIConfig
        fastapi_config = FastAPIConfig(
            server=ServerConfig(**config.get("server", {})),
            cors=CORSConfig(**config.get("cors", {})),
            storage=StorageConfig(**config.get("storage", {})),
            auth=AuthConfig(**config.get("auth", {})),
            rate_limit=RateLimitConfig(**config.get("rate_limit", {})),
            endpoints={name: EndpointConfig(**ep_config) for name, ep_config in config.get("endpoints", {}).items()}
        )
        return FastAPIService(fastapi_config)
    return FastAPIService()

async def run_fastapi_service(config: Optional[Dict[str, Any]] = None, host: str = "localhost", port: int = 8000):
    """Run a FastAPI service with given configuration"""
    service = create_fastapi_service(config)
    await service.start_server(host, port)

# Legacy compatibility - maintain the original app instance
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create a simple service for backward compatibility
_legacy_service = FastAPIService()
_legacy_app = _legacy_service.get_app()

# Export the legacy app for backward compatibility
app = _legacy_app

# Legacy endpoints for backward compatibility
DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

@app.get("/data/{key}")
def get_data(key: str):
    """Legacy endpoint - retrieve JSON data from a file named <key>.json"""
    file_path = DATA_DIR / f"{key}.json"
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"No data found for key '{key}'")
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/data/{key}")
async def post_data(key: str, request: Request):
    """Legacy endpoint - save posted JSON payload into a file named <key>.json"""
    try:
        data = await request.json()
        file_path = DATA_DIR / f"{key}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return {"status": "success", "key": key}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON payload: {str(e)}")

if __name__ == "__main__":
    import asyncio
    
    # Default configuration - NO AUTHENTICATION (for development/testing)
    default_config = {
        "server": {
            "host": "0.0.0.0",
            "port": 8000
        },
        "auth": {
            "enabled": False  # Authentication disabled by default
        },
        "rate_limit": {
            "enabled": False  # Rate limiting disabled by default
        },
        "endpoints": {
            "data": {
                "enabled": True,
                "auth_required": False,
                "rate_limit": None
            },
            "health": {
                "enabled": True,
                "auth_required": False,
                "rate_limit": None
            },
            "keys": {
                "enabled": True,
                "auth_required": False,
                "rate_limit": None
            }
        }
    }
    
    print("🚀 Starting FastAPI service with authentication DISABLED")
    print("📡 Endpoints available:")
    print("   - POST /data/{key} - Store data")
    print("   - GET  /data/{key} - Retrieve data")
    print("   - GET  /keys       - List all keys")
    print("   - GET  /health     - Health check")
    print("🔗 Activepieces can POST to: http://localhost:8000/data/rss-digest-test")
    
    # Run with default configuration (no auth)
    asyncio.run(run_fastapi_service(default_config))
