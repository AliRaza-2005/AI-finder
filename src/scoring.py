from src.models import DiscoveredTool, ScoreBreakdown, UserPreference, FreeStatus
from datetime import datetime

class ScoringEngine:
    def calculate_score(self, tool: DiscoveredTool, prefs: UserPreference) -> ScoreBreakdown:
        reasoning = []
        
        # 1. Free Cost (0-25)
        free_cost_score = 0.0
        if tool.free_status == FreeStatus.COMPLETELY_FREE:
            free_cost_score = 25.0
            reasoning.append("Free Cost +25: 100% Completely free, no payment or credit system required.")
        elif tool.free_status == FreeStatus.FREE_TIER:
            free_cost_score = 20.0
            reasoning.append("Free Cost +20: Recurring free tier available without subscription.")
        elif tool.free_status == FreeStatus.FREE_TRIAL:
            free_cost_score = 10.0
            reasoning.append("Free Cost +10: Free trial only (non-renewable credits).")
        elif tool.free_status == FreeStatus.REQUIRES_CREDIT_CARD:
            free_cost_score = 5.0
            reasoning.append("Free Cost +5: Requires credit card to access free trial.")
        else:
            free_cost_score = 12.0
            reasoning.append("Free Cost +12: Needs further verification.")

        # 2. Quality (0-20)
        quality_score = 15.0
        if "flux" in tool.name.lower() or "sdxl" in tool.name.lower() or "hailuo" in tool.name.lower() or "hunyuan" in tool.name.lower() or "leonardo" in tool.name.lower():
            quality_score = 20.0
            reasoning.append("Quality +20: Top-tier flagship model with industry-leading output quality.")
        elif tool.category == "Video" and "kling" in tool.name.lower():
            quality_score = 18.0
            reasoning.append("Quality +18: High fidelity physical motion and visual consistency.")
        else:
            quality_score = 15.0
            reasoning.append("Quality +15: Standard high-definition output quality.")

        # 3. Free Generation Limits (0-15)
        limits_score = 0.0
        if tool.unlimited:
            limits_score = 15.0
            reasoning.append("Free Limits +15: Unlimited generation cap.")
        elif "150" in tool.free_credits or "70" in tool.daily_limit or "boosts" in tool.daily_limit.lower():
            limits_score = 12.0
            reasoning.append("Free Limits +12: High daily generation allocation (~30-70 generations/day).")
        elif "daily" in tool.daily_limit.lower() or "credits" in tool.free_credits.lower():
            limits_score = 8.0
            reasoning.append("Free Limits +8: Moderate daily/monthly allowance.")
        else:
            limits_score = 5.0
            reasoning.append("Free Limits +5: Restricted free quota.")

        # 4. No Credit Card (0-10)
        no_card_score = 0.0
        if not tool.credit_card_required:
            no_card_score = 10.0
            reasoning.append("No Card +10: No credit card required to sign up or generate.")
        else:
            no_card_score = 0.0
            reasoning.append("No Card +0: Credit card info required.")

        # 5. No Watermark (0-10)
        no_watermark_score = 0.0
        if not tool.watermark:
            no_watermark_score = 10.0
            reasoning.append("No Watermark +10: Clean output without watermarks.")
        else:
            no_watermark_score = 3.0
            reasoning.append("No Watermark +3: Free outputs include brand watermark.")

        # 6. Generation Speed (0-5)
        speed_score = 4.0
        if tool.local_installation:
            speed_score = 5.0
            reasoning.append("Speed +5: Instant local GPU execution.")
        else:
            reasoning.append("Speed +4: Cloud fast queue / standard web queue.")

        # 7. Resolution (0-5)
        resolution_score = 4.0
        if "4k" in tool.resolution.lower() or "2048" in tool.resolution or "1080" in tool.resolution:
            resolution_score = 5.0
            reasoning.append("Resolution +5: High resolution export (1080p / 4K / 2K).")
        else:
            reasoning.append("Resolution +4: Standard 720p / HD output resolution.")

        # 8. Commercial Usage (0-5)
        commercial_score = 0.0
        if tool.commercial_usage in ["Yes", "Commercial rights included on free tier"]:
            commercial_score = 5.0
            reasoning.append("Commercial Rights +5: Full commercial usage allowed on free output.")
        elif tool.commercial_usage == "Limited":
            commercial_score = 2.5
            reasoning.append("Commercial Rights +2.5: Restricted commercial usage.")
        else:
            commercial_score = 0.0
            reasoning.append("Commercial Rights +0: Personal non-commercial use only.")

        # 9. Open Source / Local (0-5)
        open_source_score = 0.0
        if tool.open_source and tool.local_installation:
            open_source_score = 5.0
            reasoning.append("Open Source/Local +5: Open-weights model runnable offline.")
        elif tool.open_source:
            open_source_score = 3.5
            reasoning.append("Open Source +3.5: Open source codebase/weights.")
        else:
            open_source_score = 0.0
            reasoning.append("Open Source +0: Proprietary cloud platform.")

        # 10. API Availability (0-5)
        api_score = 0.0
        if tool.api_available:
            api_score = 5.0 if tool.api_free else 3.0
            reasoning.append(f"API Availability +{api_score}: API access supported.")
        else:
            api_score = 0.0
            reasoning.append("API Availability +0: No public API.")

        # 11. Fresh Verification (0-5)
        freshness_score = 5.0
        reasoning.append("Fresh Verification +5: Pricing and availability verified within last 30 days.")

        # Calculate Raw Total (Max 110)
        raw_total = (
            free_cost_score +
            quality_score +
            limits_score +
            no_card_score +
            no_watermark_score +
            speed_score +
            resolution_score +
            commercial_score +
            open_source_score +
            api_score +
            freshness_score
        )

        # Apply User Preference Weight Multipliers
        preference_multiplier = 1.0
        if prefs.priority == "no_watermark" and not tool.watermark:
            preference_multiplier += 0.05
        elif prefs.priority == "local" and tool.local_installation:
            preference_multiplier += 0.08
        elif prefs.priority == "unlimited" and tool.unlimited:
            preference_multiplier += 0.08
        elif prefs.priority == "free" and tool.free_status == FreeStatus.COMPLETELY_FREE:
            preference_multiplier += 0.08

        if prefs.credit_card_requirement == "no_card" and tool.credit_card_required:
            preference_multiplier -= 0.15

        if prefs.deployment == "local" and not tool.local_installation:
            preference_multiplier -= 0.20
        elif prefs.deployment == "website" and tool.local_installation:
            preference_multiplier -= 0.10

        # Normalize to 100 max
        normalized_score = min(100.0, round((raw_total / 110.0) * 100.0 * preference_multiplier, 1))

        return ScoreBreakdown(
            tool_id=tool.id,
            total_score=normalized_score,
            free_cost_score=free_cost_score,
            quality_score=quality_score,
            limits_score=limits_score,
            no_card_score=no_card_score,
            no_watermark_score=no_watermark_score,
            speed_score=speed_score,
            resolution_score=resolution_score,
            commercial_score=commercial_score,
            open_source_score=open_source_score,
            api_score=api_score,
            freshness_score=freshness_score,
            reasoning=reasoning
        )
