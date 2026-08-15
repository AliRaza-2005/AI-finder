from typing import List, Dict, Optional, Any
from src.models import DiscoveredTool, UserPreference, FreeStatus

class RecommendationEngine:
    def generate_best_for_badges(self, tools: List[DiscoveredTool]) -> Dict[str, Optional[DiscoveredTool]]:
        """Categorizes top tools for specific user needs."""
        badges: Dict[str, Optional[DiscoveredTool]] = {
            "🏆 Best Overall": None,
            "💰 Best Completely Free": None,
            "🎨 Best Image Quality": None,
            "🎬 Best Video Quality": None,
            "♾️ Best Unlimited Option": None,
            "🚫 Best Without Watermark": None,
            "💳 Best Without Credit Card": None,
            "💻 Best Local/Offline": None,
            "⚡ Best Fast Generation": None,
            "🔓 Best Open Source": None
        }

        if not tools:
            return badges

        # Sort by score for fallback
        sorted_tools = sorted(tools, key=lambda t: t.score, reverse=True)
        badges["🏆 Best Overall"] = sorted_tools[0]

        # 💰 Best Completely Free
        completely_free = [t for t in sorted_tools if t.free_status == FreeStatus.COMPLETELY_FREE]
        badges["💰 Best Completely Free"] = completely_free[0] if completely_free else None

        # 🎨 Best Image Quality
        image_tools = [t for t in sorted_tools if t.category in ["Image", "Both"]]
        badges["🎨 Best Image Quality"] = image_tools[0] if image_tools else None

        # 🎬 Best Video Quality
        video_tools = [t for t in sorted_tools if t.category in ["Video", "Both"]]
        badges["🎬 Best Video Quality"] = video_tools[0] if video_tools else None

        # ♾️ Best Unlimited Option
        unlimited_tools = [t for t in sorted_tools if t.unlimited]
        badges["♾️ Best Unlimited Option"] = unlimited_tools[0] if unlimited_tools else None

        # 🚫 Best Without Watermark
        no_watermark = [t for t in sorted_tools if not t.watermark]
        badges["🚫 Best Without Watermark"] = no_watermark[0] if no_watermark else None

        # 💳 Best Without Credit Card
        no_card = [t for t in sorted_tools if not t.credit_card_required]
        badges["💳 Best Without Credit Card"] = no_card[0] if no_card else None

        # 💻 Best Local/Offline
        local_tools = [t for t in sorted_tools if t.local_installation]
        badges["💻 Best Local/Offline"] = local_tools[0] if local_tools else None

        # ⚡ Best Fast Generation
        fast_tools = [t for t in sorted_tools if not t.gpu_required or t.local_installation]
        badges["⚡ Best Fast Generation"] = fast_tools[0] if fast_tools else None

        # 🔓 Best Open Source
        open_source = [t for t in sorted_tools if t.open_source]
        badges["🔓 Best Open Source"] = open_source[0] if open_source else None

        return badges

    def generate_final_summary(self, top_tool: DiscoveredTool, prefs: UserPreference) -> Dict[str, Any]:
        """Generates evidence-backed final recommendation narrative."""
        why_bullets = []
        limitation_bullets = []

        # Why bullets
        why_bullets.append(f"Free Status: {top_tool.free_status.value if isinstance(top_tool.free_status, FreeStatus) else top_tool.free_status}")
        if not top_tool.credit_card_required:
            why_bullets.append("No credit card required")
        if not top_tool.watermark:
            why_bullets.append("No watermark on free outputs")
        if top_tool.unlimited:
            why_bullets.append("Unlimited generations available")
        else:
            why_bullets.append(f"Generous allocation: {top_tool.free_credits}")
        if top_tool.local_installation:
            why_bullets.append("Can be run 100% offline locally")

        # Limitations
        if top_tool.account_required:
            limitation_bullets.append("Requires free account registration")
        if top_tool.watermark:
            limitation_bullets.append("Free tier output includes brand watermark")
        if not top_tool.unlimited and top_tool.daily_limit != "Unknown":
            limitation_bullets.append(f"Daily generation cap: {top_tool.daily_limit}")
        if top_tool.gpu_required and top_tool.local_installation:
            limitation_bullets.append("Requires dedicated GPU VRAM (12GB+ recommended)")

        return {
            "tool_name": top_tool.name,
            "score": top_tool.score,
            "why": why_bullets,
            "limitations": limitation_bullets,
            "website": top_tool.official_website,
            "last_verified": top_tool.last_verified
        }
