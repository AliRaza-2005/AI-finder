import re
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime
from src.models import DiscoveredTool, FreeStatus, Evidence, ToolCategory
from src.extraction import WebExtractor

class VerificationEngine:
    def __init__(self):
        self.extractor = WebExtractor()

    def classify_source_type(self, url: str) -> Tuple[str, int]:
        """Returns (source_type, reliability_score) based on hierarchy."""
        url_lower = url.lower()
        if "pricing" in url_lower or "plans" in url_lower:
            return ("official_pricing", 7)
        elif "github.com" in url_lower:
            return ("github", 6)
        elif "huggingface.co" in url_lower:
            return ("huggingface", 6)
        elif "docs." in url_lower or "/docs" in url_lower:
            return ("official_docs", 6)
        elif any(domain in url_lower for domain in ["techcrunch.com", "tomsguide.com", "therundown.ai", "venturebeat.com"]):
            return ("review", 4)
        else:
            return ("general", 5)

    def analyze_pricing_text(self, text: str, url: str) -> Dict[str, Any]:
        """Analyzes text content to extract pricing, limits, watermark, and card requirements."""
        text_lower = text.lower()
        
        # Credit Card detection
        card_required = False
        if any(phrase in text_lower for phrase in [
            "credit card required", "enter payment details", "billing information required",
            "card required to start", "requires credit card"
        ]):
            card_required = True
        elif any(phrase in text_lower for phrase in [
            "no credit card required", "no credit card needed", "without credit card", "no card needed"
        ]):
            card_required = False

        # Watermark detection
        watermark = False
        if any(phrase in text_lower for phrase in [
            "watermark on free", "watermarked", "includes watermark", "free plan contains watermark",
            "watermark applied"
        ]):
            watermark = True
        elif any(phrase in text_lower for phrase in [
            "no watermark", "watermark free", "without watermark"
        ]):
            watermark = False

        # Open Source / Local detection
        open_source = False
        local_install = False
        if "github.com" in url or "huggingface.co" in url or any(k in text_lower for k in ["apache 2.0", "mit license", "open-source", "open source", "weights released"]):
            open_source = True
        if any(k in text_lower for k in ["comfyui", "automatic1111", "install locally", "run locally", "pip install", "git clone"]):
            local_install = True

        # Free status detection logic
        free_status = FreeStatus.NEEDS_VERIFICATION
        free_credits = "Unknown"
        daily_limit = "Unknown"
        monthly_limit = "Unknown"
        unlimited = False

        if open_source and local_install:
            free_status = FreeStatus.COMPLETELY_FREE
            unlimited = True
            free_credits = "Unlimited (Local Execution)"
            daily_limit = "Unlimited"
            monthly_limit = "Unlimited"
        elif card_required:
            free_status = FreeStatus.REQUIRES_CREDIT_CARD
        elif any(phrase in text_lower for phrase in ["free trial", "7-day trial", "trial credits", "non-renewable credits"]):
            free_status = FreeStatus.FREE_TRIAL
            free_credits = "Trial credits"
        elif any(phrase in text_lower for phrase in ["free forever", "100% free", "completely free", "free plan"]):
            if any(k in text_lower for k in ["per day", "daily", "/day"]):
                free_status = FreeStatus.FREE_TIER
                match = re.search(r'(\d+)\s*(credits|images|generations|boosts|tokens)\s*(per day|daily|\/day)', text_lower)
                if match:
                    daily_limit = f"{match.group(1)} {match.group(2)}/day"
                    free_credits = daily_limit
            elif any(k in text_lower for k in ["per month", "monthly", "/month"]):
                free_status = FreeStatus.FREE_TIER
                match = re.search(r'(\d+)\s*(credits|images|generations|tokens)\s*(per month|monthly|\/month)', text_lower)
                if match:
                    monthly_limit = f"{match.group(1)} {match.group(2)}/month"
                    free_credits = monthly_limit
            else:
                free_status = FreeStatus.FREE_TIER
                free_credits = "Free tier available"

        # Evidence Snippet Extraction
        snippets = []
        for line in text.split(". "):
            line_clean = line.strip()
            if any(k in line_clean.lower() for k in ["free", "credit", "watermark", "card", "plan", "limit", "license"]):
                if len(line_clean) > 20 and len(line_clean) < 250:
                    snippets.append(line_clean)
                    if len(snippets) >= 3:
                        break

        source_type, reliability = self.classify_source_type(url)
        evidence_snippet = ". ".join(snippets) if snippets else text[:200]

        evidence = Evidence(
            url=url,
            text_snippet=evidence_snippet,
            extracted_at=datetime.now().strftime("%Y-%m-%d"),
            reliability_score=reliability,
            source_type=source_type
        )

        return {
            "free_status": free_status,
            "free_credits": free_credits,
            "daily_limit": daily_limit,
            "monthly_limit": monthly_limit,
            "unlimited": unlimited,
            "watermark": watermark,
            "credit_card_required": card_required,
            "open_source": open_source,
            "local_installation": local_install,
            "evidence": evidence
        }

    def verify_tool(self, tool: DiscoveredTool, fetch_live: bool = False) -> DiscoveredTool:
        """Verifies a tool against official source URLs."""
        if not fetch_live or not tool.official_website:
            return tool

        # Fetch page text
        page_res = self.extractor.fetch_page_text(tool.official_website)
        if page_res["success"]:
            analysis = self.analyze_pricing_text(page_res["pricing_text"], tool.official_website)
            
            # Update attributes if verified from higher-reliability source
            tool.free_status = analysis["free_status"]
            tool.credit_card_required = analysis["credit_card_required"]
            if analysis["free_credits"] != "Unknown":
                tool.free_credits = analysis["free_credits"]
            if analysis["daily_limit"] != "Unknown":
                tool.daily_limit = analysis["daily_limit"]
            if analysis["monthly_limit"] != "Unknown":
                tool.monthly_limit = analysis["monthly_limit"]
            tool.unlimited = analysis["unlimited"]
            tool.watermark = analysis["watermark"]
            tool.open_source = tool.open_source or analysis["open_source"]
            tool.local_installation = tool.local_installation or analysis["local_installation"]
            
            # Add evidence
            tool.evidence.append(analysis["evidence"])
            tool.last_verified = datetime.now().strftime("%Y-%m-%d")

        return tool
