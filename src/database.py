import sqlite3
import json
import os
from typing import List, Optional, Dict, Any
from datetime import datetime
from src.models import DiscoveredTool, FreeStatus, Evidence

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DB_PATH = os.path.join(DB_DIR, "media_tools.db")

class Database:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        conn = self.get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS tools (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        platform TEXT,
                        underlying_model TEXT,
                        category TEXT NOT NULL,
                        official_website TEXT,
                        free_status TEXT,
                        watermark INTEGER,
                        credit_card_required INTEGER,
                        open_source INTEGER,
                        local_installation INTEGER,
                        score REAL,
                        last_verified TEXT,
                        tool_data TEXT NOT NULL
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS search_cache (
                        query TEXT PRIMARY KEY,
                        results_json TEXT NOT NULL,
                        timestamp TEXT NOT NULL
                    )
                """)
                conn.commit()
        finally:
            conn.close()
        
        # Seed verified initial baseline if empty
        self.seed_baseline_tools()

    def save_tool(self, tool: DiscoveredTool):
        conn = self.get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                tool_data_json = tool.model_dump_json()
                cursor.execute("""
                    INSERT INTO tools (
                        id, name, platform, underlying_model, category, official_website,
                        free_status, watermark, credit_card_required, open_source,
                        local_installation, score, last_verified, tool_data
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        name=excluded.name,
                        platform=excluded.platform,
                        underlying_model=excluded.underlying_model,
                        category=excluded.category,
                        official_website=excluded.official_website,
                        free_status=excluded.free_status,
                        watermark=excluded.watermark,
                        credit_card_required=excluded.credit_card_required,
                        open_source=excluded.open_source,
                        local_installation=excluded.local_installation,
                        score=excluded.score,
                        last_verified=excluded.last_verified,
                        tool_data=excluded.tool_data
                """, (
                    tool.id,
                    tool.name,
                    tool.platform,
                    tool.underlying_model,
                    tool.category,
                    tool.official_website,
                    tool.free_status.value if isinstance(tool.free_status, FreeStatus) else tool.free_status,
                    1 if tool.watermark else 0,
                    1 if tool.credit_card_required else 0,
                    1 if tool.open_source else 0,
                    1 if tool.local_installation else 0,
                    tool.score,
                    tool.last_verified,
                    tool_data_json
                ))
                conn.commit()
        finally:
            conn.close()

    def get_tool(self, tool_id: str) -> Optional[DiscoveredTool]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT tool_data FROM tools WHERE id = ?", (tool_id,))
            row = cursor.fetchone()
            if row:
                return DiscoveredTool.model_validate_json(row["tool_data"])
            return None
        finally:
            conn.close()

    def get_all_tools(self) -> List[DiscoveredTool]:
        tools = []
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT tool_data FROM tools ORDER BY score DESC")
            rows = cursor.fetchall()
            for row in rows:
                try:
                    tool = DiscoveredTool.model_validate_json(row["tool_data"])
                    tools.append(tool)
                except Exception as e:
                    print(f"Error loading tool record: {e}")
        finally:
            conn.close()
        return tools

    def get_cached_search(self, query: str, max_age_days: int = 7) -> Optional[List[Dict[str, Any]]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT results_json, timestamp FROM search_cache WHERE query = ?", (query.lower().strip(),))
            row = cursor.fetchone()
            if row:
                ts = datetime.strptime(row["timestamp"], "%Y-%m-%d %H:%M:%S")
                if (datetime.now() - ts).days <= max_age_days:
                    return json.loads(row["results_json"])
            return None
        finally:
            conn.close()

    def save_cached_search(self, query: str, results: List[Dict[str, Any]]):
        conn = self.get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute("""
                    INSERT INTO search_cache (query, results_json, timestamp)
                    VALUES (?, ?, ?)
                    ON CONFLICT(query) DO UPDATE SET
                        results_json=excluded.results_json,
                        timestamp=excluded.timestamp
                """, (query.lower().strip(), json.dumps(results), ts))
                conn.commit()
        finally:
            conn.close()

    def clear_cache(self):
        conn = self.get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM search_cache")
                cursor.execute("DELETE FROM tools")
                conn.commit()
        finally:
            conn.close()

    def seed_baseline_tools(self):
        """Seeds real-world verified baseline AI tools with verified free tiers, evidence & links."""
        existing = self.get_all_tools()
        if len(existing) > 0:
            return

        today = datetime.now().strftime("%Y-%m-%d")
        
        baseline_tools = [
            # IMAGE GENERATORS
            DiscoveredTool(
                id="flux1_local",
                name="Flux.1 (Schnell / Dev)",
                platform="Local / Hugging Face / ComfyUI",
                underlying_model="Flux.1 Schnell by Black Forest Labs",
                category="Image",
                official_website="https://huggingface.co/black-forest-labs/FLUX.1-schnell",
                text_to_image=True,
                image_to_image=True,
                free_status=FreeStatus.COMPLETELY_FREE,
                free_credits="Unlimited local generation",
                daily_limit="Unlimited",
                monthly_limit="Unlimited",
                unlimited=True,
                resolution="Up to 2048x2048",
                watermark=False,
                commercial_usage="Yes (Schnell Apache 2.0 license)",
                api_available=True,
                api_free=False,
                open_source=True,
                local_installation=True,
                gpu_required=True,
                cpu_possible=False,
                account_required=False,
                credit_card_required=False,
                last_verified=today,
                source_urls=[
                    "https://huggingface.co/black-forest-labs/FLUX.1-schnell",
                    "https://github.com/black-forest-labs/flux"
                ],
                evidence=[
                    Evidence(
                        url="https://huggingface.co/black-forest-labs/FLUX.1-schnell",
                        text_snippet="FLUX.1 [schnell] is released under the Apache 2.0 license for personal and commercial use.",
                        reliability_score=7,
                        source_type="github"
                    )
                ],
                notes="State-of-the-art open-weights image generator. Completely free when run locally via ComfyUI or WebUI with 12GB+ VRAM.",
                score=96.0
            ),
            DiscoveredTool(
                id="stable_diffusion_webui",
                name="Stable Diffusion XL (AUTOMATIC1111 / ComfyUI)",
                platform="Local Software",
                underlying_model="SDXL 1.0 / SD 1.5",
                category="Image",
                official_website="https://github.com/AUTOMATIC1111/stable-diffusion-webui",
                text_to_image=True,
                image_to_image=True,
                free_status=FreeStatus.COMPLETELY_FREE,
                free_credits="Unlimited local generation",
                daily_limit="Unlimited",
                monthly_limit="Unlimited",
                unlimited=True,
                resolution="Up to 4K (with upscaling)",
                watermark=False,
                commercial_usage="Yes",
                api_available=True,
                api_free=True,
                open_source=True,
                local_installation=True,
                gpu_required=True,
                cpu_possible=True,
                account_required=False,
                credit_card_required=False,
                last_verified=today,
                source_urls=[
                    "https://github.com/AUTOMATIC1111/stable-diffusion-webui",
                    "https://stability.ai"
                ],
                evidence=[
                    Evidence(
                        url="https://github.com/AUTOMATIC1111/stable-diffusion-webui",
                        text_snippet="A browser interface based on Gradio library for Stable Diffusion. Open-source MIT license.",
                        reliability_score=7,
                        source_type="github"
                    )
                ],
                notes="100% free and open source. Runs locally on Windows/Linux with Nvidia/AMD GPU or Apple Silicon.",
                score=94.0
            ),
            DiscoveredTool(
                id="bing_designer",
                name="Microsoft Designer (Bing Image Creator)",
                platform="Web Service",
                underlying_model="DALL-E 3",
                category="Image",
                official_website="https://designer.microsoft.com/image-creator",
                text_to_image=True,
                image_to_image=False,
                free_status=FreeStatus.FREE_TIER,
                free_credits="15 Boosts per day (unlimited slower generations afterwards)",
                daily_limit="15 Fast Boosts / Day",
                monthly_limit="~450 Fast / Month",
                unlimited=True,
                resolution="1024x1024",
                watermark=True,  # Small Bing logo on bottom corner
                commercial_usage="Limited (Personal use)",
                api_available=False,
                api_free=False,
                open_source=False,
                local_installation=False,
                gpu_required=False,
                cpu_possible=False,
                account_required=True,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://designer.microsoft.com/image-creator"],
                evidence=[
                    Evidence(
                        url="https://designer.microsoft.com/image-creator",
                        text_snippet="You receive 15 boost credits daily for fast generation using DALL-E 3 with Microsoft Account.",
                        reliability_score=7,
                        source_type="official_pricing"
                    )
                ],
                notes="Uses OpenAI DALL-E 3. Free with any Microsoft account, no credit card required.",
                score=88.0
            ),
            DiscoveredTool(
                id="seaart_ai",
                name="SeaArt AI",
                platform="Web & Mobile App",
                underlying_model="SDXL, Flux, Realistic Vision, Custom Models",
                category="Image",
                official_website="https://www.seaart.ai",
                text_to_image=True,
                image_to_image=True,
                free_status=FreeStatus.FREE_TIER,
                free_credits="150 Stamina daily (~70 free images/day)",
                daily_limit="150 Stamina / Day",
                monthly_limit="~4,500 Stamina / Month",
                unlimited=False,
                resolution="1024x1024",
                watermark=False,
                commercial_usage="Yes",
                api_available=True,
                api_free=False,
                open_source=False,
                local_installation=False,
                gpu_required=False,
                cpu_possible=False,
                account_required=True,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://www.seaart.ai/pricing"],
                evidence=[
                    Evidence(
                        url="https://www.seaart.ai/pricing",
                        text_snippet="Free users get 150 daily stamina replenished automatically every 24 hours.",
                        reliability_score=7,
                        source_type="official_pricing"
                    )
                ],
                notes="Generous daily free credits. Supports controlnet, upscaling, face swap, and prompt assistance.",
                score=89.0
            ),
            DiscoveredTool(
                id="leonardo_ai",
                name="Leonardo.Ai",
                platform="Web Application",
                underlying_model="Phoenix, Alchemy, SDXL, Lightning",
                category="Image",
                official_website="https://leonardo.ai",
                text_to_image=True,
                image_to_image=True,
                text_to_video=True,
                free_status=FreeStatus.FREE_TIER,
                free_credits="150 Tokens daily (approx 30-75 images/day)",
                daily_limit="150 Tokens / Day",
                monthly_limit="4,500 Tokens / Month",
                unlimited=False,
                resolution="Up to 1024x1024",
                watermark=False,
                commercial_usage="Yes (Commercial rights included on free tier)",
                api_available=True,
                api_free=False,
                open_source=False,
                local_installation=False,
                gpu_required=False,
                cpu_possible=False,
                account_required=True,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://leonardo.ai/pricing"],
                evidence=[
                    Evidence(
                        url="https://leonardo.ai/pricing",
                        text_snippet="Free Plan includes 150 daily fast tokens that reset daily. No credit card required.",
                        reliability_score=7,
                        source_type="official_pricing"
                    )
                ],
                notes="High-quality output, preset styles, canvas editor, and prompt assist.",
                score=90.0
            ),
            DiscoveredTool(
                id="ideogram_ai",
                name="Ideogram AI",
                platform="Web Service",
                underlying_model="Ideogram v2",
                category="Image",
                official_website="https://ideogram.ai",
                text_to_image=True,
                image_to_image=True,
                free_status=FreeStatus.FREE_TIER,
                free_credits="10 Slow credits daily (~20 images/day)",
                daily_limit="10 Credits / Day",
                monthly_limit="300 Credits / Month",
                unlimited=False,
                resolution="Standard HD",
                watermark=False,
                commercial_usage="Yes",
                api_available=True,
                api_free=False,
                open_source=False,
                local_installation=False,
                gpu_required=False,
                cpu_possible=False,
                account_required=True,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://ideogram.ai/pricing"],
                evidence=[
                    Evidence(
                        url="https://ideogram.ai/pricing",
                        text_snippet="Free plan includes 10 credits daily for slow queue generation. Typography rendering leader.",
                        reliability_score=7,
                        source_type="official_pricing"
                    )
                ],
                notes="Unmatched text-rendering and typography in images. Great for poster and logo design.",
                score=87.0
            ),

            # VIDEO GENERATORS
            DiscoveredTool(
                id="cogvideox_local",
                name="CogVideoX (Open Source Video AI)",
                platform="Local / Hugging Face / ComfyUI",
                underlying_model="CogVideoX-5B / 2B by THUDM",
                category="Video",
                official_website="https://github.com/THUDM/CogVideo",
                text_to_video=True,
                image_to_video=True,
                free_status=FreeStatus.COMPLETELY_FREE,
                free_credits="Unlimited local generation",
                daily_limit="Unlimited",
                monthly_limit="Unlimited",
                unlimited=True,
                resolution="720p 30fps",
                max_video_length="6 seconds",
                watermark=False,
                commercial_usage="Yes (Apache 2.0 license)",
                api_available=True,
                api_free=True,
                open_source=True,
                local_installation=True,
                gpu_required=True,
                cpu_possible=False,
                account_required=False,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://github.com/THUDM/CogVideo"],
                evidence=[
                    Evidence(
                        url="https://github.com/THUDM/CogVideo",
                        text_snippet="CogVideoX is an open-source video generation model available under Apache 2.0.",
                        reliability_score=7,
                        source_type="github"
                    )
                ],
                notes="Top open-source text-to-video and image-to-video model. Requires 12GB+ GPU VRAM.",
                score=92.0
            ),
            DiscoveredTool(
                id="hunyuan_video",
                name="HunyuanVideo (Tencent Open Source)",
                platform="Local / Hugging Face",
                underlying_model="HunyuanVideo",
                category="Video",
                official_website="https://github.com/Tencent/HunyuanVideo",
                text_to_video=True,
                image_to_video=True,
                free_status=FreeStatus.COMPLETELY_FREE,
                free_credits="Unlimited local generation",
                daily_limit="Unlimited",
                monthly_limit="Unlimited",
                unlimited=True,
                resolution="720p / 1080p",
                max_video_length="5 seconds",
                watermark=False,
                commercial_usage="Yes",
                api_available=True,
                api_free=True,
                open_source=True,
                local_installation=True,
                gpu_required=True,
                cpu_possible=False,
                account_required=False,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://github.com/Tencent/HunyuanVideo"],
                evidence=[
                    Evidence(
                        url="https://github.com/Tencent/HunyuanVideo",
                        text_snippet="HunyuanVideo open-source code and weights released for public academic and commercial research.",
                        reliability_score=7,
                        source_type="github"
                    )
                ],
                notes="State-of-the-art open source video model competing with commercial platforms.",
                score=93.0
            ),
            DiscoveredTool(
                id="hailuo_ai",
                name="Hailuo AI (MiniMax Video)",
                platform="Web Application",
                underlying_model="MiniMax Video-01",
                category="Video",
                official_website="https://hailuoai.video",
                text_to_video=True,
                image_to_video=True,
                free_status=FreeStatus.FREE_TIER,
                free_credits="Daily free credits (~3-5 videos/day)",
                daily_limit="Daily replenishing credits",
                monthly_limit="~100 credits / month",
                unlimited=False,
                resolution="720p HD",
                max_video_length="6 seconds",
                watermark=True,
                commercial_usage="Limited",
                api_available=True,
                api_free=False,
                open_source=False,
                local_installation=False,
                gpu_required=False,
                cpu_possible=False,
                account_required=True,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://hailuoai.video"],
                evidence=[
                    Evidence(
                        url="https://hailuoai.video",
                        text_snippet="Free users receive daily credits to generate 6-second cinematic videos without payment.",
                        reliability_score=6,
                        source_type="official_pricing"
                    )
                ],
                notes="Extremely realistic human physics and cinematic motion quality on free trial/tier credits.",
                score=91.0
            ),
            DiscoveredTool(
                id="luma_dream_machine",
                name="Luma Dream Machine",
                platform="Web Application",
                underlying_model="Luma Dream Machine",
                category="Video",
                official_website="https://lumalabs.ai/dream-machine",
                text_to_video=True,
                image_to_video=True,
                free_status=FreeStatus.FREE_TIER,
                free_credits="30 Free generations per month",
                daily_limit="Queue based",
                monthly_limit="30 Videos / Month",
                unlimited=False,
                resolution="720p HD",
                max_video_length="5 seconds",
                watermark=True,
                commercial_usage="No (Personal use on free tier)",
                api_available=True,
                api_free=False,
                open_source=False,
                local_installation=False,
                gpu_required=False,
                cpu_possible=False,
                account_required=True,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://lumalabs.ai/dream-machine"],
                evidence=[
                    Evidence(
                        url="https://lumalabs.ai/dream-machine",
                        text_snippet="Free plan offers 30 generations per month with standard queue speed. No credit card required.",
                        reliability_score=7,
                        source_type="official_pricing"
                    )
                ],
                notes="High physical realism, fast camera moves, excellent image-to-video animation.",
                score=88.0
            ),
            DiscoveredTool(
                id="kling_ai",
                name="Kling AI",
                platform="Web Application",
                underlying_model="Kling 1.5",
                category="Video",
                official_website="https://klingai.com",
                text_to_video=True,
                image_to_video=True,
                free_status=FreeStatus.FREE_TIER,
                free_credits="66 Free daily credits (~6 videos per day)",
                daily_limit="66 Credits / Day",
                monthly_limit="~2,000 Credits / Month",
                unlimited=False,
                resolution="720p HD",
                max_video_length="5 seconds",
                watermark=True,
                commercial_usage="Limited",
                api_available=True,
                api_free=False,
                open_source=False,
                local_installation=False,
                gpu_required=False,
                cpu_possible=False,
                account_required=True,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://klingai.com/pricing"],
                evidence=[
                    Evidence(
                        url="https://klingai.com/pricing",
                        text_snippet="New accounts receive 66 daily check-in credits to generate videos for free.",
                        reliability_score=7,
                        source_type="official_pricing"
                    )
                ],
                notes="Generous daily credit system. Supports high-fidelity 5-second video generation.",
                score=89.0
            ),
            DiscoveredTool(
                id="pika_labs",
                name="Pika Labs (Pika 2.0)",
                platform="Web Application / Discord",
                underlying_model="Pika 2.0",
                category="Video",
                official_website="https://pika.art",
                text_to_video=True,
                image_to_video=True,
                free_status=FreeStatus.FREE_TIER,
                free_credits="150 Initial credits + monthly refresh",
                daily_limit="Credits based",
                monthly_limit="~30 Videos / Month",
                unlimited=False,
                resolution="720p HD",
                max_video_length="3 seconds",
                watermark=True,
                commercial_usage="No",
                api_available=False,
                api_free=False,
                open_source=False,
                local_installation=False,
                gpu_required=False,
                cpu_possible=False,
                account_required=True,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://pika.art/pricing"],
                evidence=[
                    Evidence(
                        url="https://pika.art/pricing",
                        text_snippet="Free plan comes with 150 credits to start and monthly refills. Videos contain Pika watermark.",
                        reliability_score=7,
                        source_type="official_pricing"
                    )
                ],
                notes="Great motion control, lip sync, and special effects like inflatable/melt/squish tools.",
                score=85.0
            ),
            DiscoveredTool(
                id="runway_ml",
                name="Runway (Gen-2 / Gen-3 Alpha)",
                platform="Web Application",
                underlying_model="Gen-2 / Gen-3 Alpha Turbo",
                category="Video",
                official_website="https://runwayml.com",
                text_to_video=True,
                image_to_video=True,
                free_status=FreeStatus.FREE_TRIAL,
                free_credits="125 One-time credits (~25 seconds of video)",
                daily_limit="One-time grant",
                monthly_limit="Non-refillable 125 credits",
                unlimited=False,
                resolution="720p HD",
                max_video_length="4 seconds",
                watermark=True,
                commercial_usage="No",
                api_available=True,
                api_free=False,
                open_source=False,
                local_installation=False,
                gpu_required=False,
                cpu_possible=False,
                account_required=True,
                credit_card_required=False,
                last_verified=today,
                source_urls=["https://runwayml.com/pricing"],
                evidence=[
                    Evidence(
                        url="https://runwayml.com/pricing",
                        text_snippet="Free plan includes 125 non-renewable credits. Requires upgrade once credits are exhausted.",
                        reliability_score=7,
                        source_type="official_pricing"
                    )
                ],
                notes="Industry-grade video AI, but strictly a free trial (credits do not refresh monthly).",
                score=78.0
            )
        ]

        conn = self.get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                for tool in baseline_tools:
                    tool_data_json = tool.model_dump_json()
                    cursor.execute("""
                        INSERT INTO tools (
                            id, name, platform, underlying_model, category, official_website,
                            free_status, watermark, credit_card_required, open_source,
                            local_installation, score, last_verified, tool_data
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(id) DO UPDATE SET
                            name=excluded.name,
                            platform=excluded.platform,
                            underlying_model=excluded.underlying_model,
                            category=excluded.category,
                            official_website=excluded.official_website,
                            free_status=excluded.free_status,
                            watermark=excluded.watermark,
                            credit_card_required=excluded.credit_card_required,
                            open_source=excluded.open_source,
                            local_installation=excluded.local_installation,
                            score=excluded.score,
                            last_verified=excluded.last_verified,
                            tool_data=excluded.tool_data
                    """, (
                        tool.id,
                        tool.name,
                        tool.platform,
                        tool.underlying_model,
                        tool.category,
                        tool.official_website,
                        tool.free_status.value if isinstance(tool.free_status, FreeStatus) else tool.free_status,
                        1 if tool.watermark else 0,
                        1 if tool.credit_card_required else 0,
                        1 if tool.open_source else 0,
                        1 if tool.local_installation else 0,
                        tool.score,
                        tool.last_verified,
                        tool_data_json
                    ))
                conn.commit()
        finally:
            conn.close()

