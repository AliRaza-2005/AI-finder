from typing import List, Dict, Any, Tuple
from src.models import DiscoveredTool, UserPreference, ScoreBreakdown
from src.scoring import ScoringEngine

class RankingEngine:
    def __init__(self):
        self.scoring_engine = ScoringEngine()

    def rank_tools(self, tools: List[DiscoveredTool], prefs: UserPreference) -> Tuple[List[DiscoveredTool], List[DiscoveredTool], List[DiscoveredTool], Dict[str, ScoreBreakdown]]:
        """Scores and splits tools into Image, Video, and Local rankings."""
        breakdowns = {}
        scored_tools = []

        for tool in tools:
            breakdown = self.scoring_engine.calculate_score(tool, prefs)
            tool.score = breakdown.total_score
            breakdowns[tool.id] = breakdown
            scored_tools.append(tool)

        # Sort descending by score
        scored_tools.sort(key=lambda t: t.score, reverse=True)

        image_tools = [t for t in scored_tools if t.category in ["Image", "Both"]]
        video_tools = [t for t in scored_tools if t.category in ["Video", "Both"]]
        local_tools = [t for t in scored_tools if t.local_installation or t.open_source]

        return image_tools, video_tools, local_tools, breakdowns
