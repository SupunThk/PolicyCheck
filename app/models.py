from pydantic import BaseModel,Field
from datetime import datetime, timezone

class ChatRequest(BaseModel):
    message:str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="The users message to the agent"
        
        )
    thread_id:str = Field(
        default="default",
        description="conversation thread id"
    )

class ChatResponse(BaseModel):

    response:str
    thread_id:str
    model_used:str
    cached:bool
    processing_time_ms:float
    timestamp:str= Field(default_factory=lambda: datetime.now(timezone.utc))

class HealthResponse(BaseModel):

    status:str = "healthy"
    enviroment:str
    version:str = "1.0.0"
    check:dict = {}

class MetricsResponse(BaseModel):

    total_requests:int
    total_errors:int
    error_rate:str
    avg_latency_ms:float
    cache_hit_rate:str
    total_input_tokens:int
    total_output_tokens:int


class ErrorResponse(BaseModel):
    error:str
    detail:str |None = None
    request_id:str |None = None 


