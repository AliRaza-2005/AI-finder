import re
from src.models import UserPreference, ToolCategory

class NaturalLanguageParser:
    def parse(self, text: str) -> UserPreference:
        text_lower = text.lower().strip()
        
        # Category detection
        category = ToolCategory.BOTH
        if any(k in text_lower for k in ["video", "videos", "animation", "motion", "text to video", "image to video"]):
            if any(k in text_lower for k in ["image", "images", "photo", "art"]) and not "image to video" in text_lower:
                category = ToolCategory.BOTH
            else:
                category = ToolCategory.VIDEO
        elif any(k in text_lower for k in ["image", "images", "photo", "art", "picture", "logo"]):
            category = ToolCategory.IMAGE

        # Deployment detection
        deployment = "both"
        if any(k in text_lower for k in ["weak laptop", "online", "web", "browser", "cloud", "no install"]):
            deployment = "website"
        elif any(k in text_lower for k in ["local", "offline", "install", "installation", "my PC", "my computer", "gpu"]):
            deployment = "local"

        # Watermark preference
        watermark_acceptable = True
        if any(k in text_lower for k in ["without watermark", "no watermark", "watermark free", "clean output"]):
            watermark_acceptable = False

        # Credit card requirement
        credit_card_requirement = "either"
        if any(k in text_lower for k in ["no credit card", "without credit card", "no card", "don't ask for card"]):
            credit_card_requirement = "no_card"

        # Priority detection
        priority = "balanced"
        if any(k in text_lower for k in ["unlimited", "no limit"]):
            priority = "unlimited"
        elif any(k in text_lower for k in ["quality", "cinematic", "best looking", "high res"]):
            priority = "quality"
        elif any(k in text_lower for k in ["without watermark", "no watermark"]):
            priority = "no_watermark"
        elif any(k in text_lower for k in ["local", "offline"]):
            priority = "local"
        elif any(k in text_lower for k in ["completely free", "100% free", "cheap"]):
            priority = "free"

        return UserPreference(
            category=category,
            deployment=deployment,
            watermark_acceptable=watermark_acceptable,
            credit_card_requirement=credit_card_requirement,
            priority=priority,
            raw_query=text
        )
