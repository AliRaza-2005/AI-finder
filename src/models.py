from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class FreeStatus(str, Enum):
    COMPLETELY_FREE = "Completely Free"
    FREE_TIER = "Free Tier"
    FREE_TRIAL = "Free Trial"
    FREEMIUM = "Freemium"
    PAID = "Paid"
    REQUIRES_CREDIT_CARD = "Requires Credit Card"
    NEEDS_VERIFICATION = "Needs Verification"

class ToolCategory(str, Enum):
    IMAGE = "Image"
    VIDEO = "Video"
    BOTH = "Both"

class UserPreference(BaseModel):
    category: ToolCategory = ToolCategory.BOTH
    deployment: str = "both"  # "website", "local", "both"
    watermark_acceptable: bool = True
    credit_card_requirement: str = "either"  # "no_card", "no_account", "either"
    priority: str = "balanced"  # "quality", "free", "unlimited", "no_watermark", "local", "speed"
    raw_query: Optional[str] = None

class Evidence(BaseModel):
    url: str
    text_snippet: str
    extracted_at: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    reliability_score: int = 5  # 1 (lowest) to 7 (highest - official pricing)
    source_type: str = "general"  # "official_pricing", "official_docs", "github", "huggingface", "review"

class DiscoveredTool(BaseModel):
    id: str
    name: str
    platform: str
    underlying_model: Optional[str] = None
    category: str = "Image"  # "Image", "Video", "Both"
    official_website: str
    
    # Generation types
    text_to_image: bool = False
    image_to_image: bool = False
    text_to_video: bool = False
    image_to_video: bool = False
    video_to_video: bool = False

    # Free Status & Pricing Details
    free_status: FreeStatus = FreeStatus.NEEDS_VERIFICATION
    free_credits: str = "Unknown"
    daily_limit: str = "Unknown"
    monthly_limit: str = "Unknown"
    unlimited: bool = False
    
    # Technical & Usage Details
    resolution: str = "Standard HD"
    max_video_length: str = "N/A"
    watermark: bool = False
    commercial_usage: str = "Unknown"  # "Yes", "No", "Limited", "Unknown"
    
    # API & Open Source
    api_available: bool = False
    api_free: bool = False
    open_source: bool = False
    local_installation: bool = False
    gpu_required: bool = False
    cpu_possible: bool = False
    
    # Account & Access
    account_required: bool = True
    credit_card_required: bool = False
    
    # Verification & Metadata
    last_verified: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    source_urls: List[str] = Field(default_factory=list)
    evidence: List[Evidence] = Field(default_factory=list)
    notes: str = ""
    score: float = 0.0

class ScoreBreakdown(BaseModel):
    tool_id: str
    total_score: float
    free_cost_score: float = 0.0
    quality_score: float = 0.0
    limits_score: float = 0.0
    no_card_score: float = 0.0
    no_watermark_score: float = 0.0
    speed_score: float = 0.0
    resolution_score: float = 0.0
    commercial_score: float = 0.0
    open_source_score: float = 0.0
    api_score: float = 0.0
    freshness_score: float = 0.0
    reasoning: List[str] = Field(default_factory=list)

class ResearchReport(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    query: str
    user_preferences: UserPreference
    total_discovered: int = 0
    total_verified: int = 0
    top_image_tools: List[DiscoveredTool] = Field(default_factory=list)
    top_video_tools: List[DiscoveredTool] = Field(default_factory=list)
    top_local_tools: List[DiscoveredTool] = Field(default_factory=list)
    best_for: Dict[str, Optional[DiscoveredTool]] = Field(default_factory=dict)
    conflicts_detected: List[str] = Field(default_factory=list)
