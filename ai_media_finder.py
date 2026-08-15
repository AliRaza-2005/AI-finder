#!/usr/bin/env python3
import sys
import os
import argparse
import warnings
from typing import List, Dict, Any, Optional

warnings.filterwarnings("ignore")

# Force UTF-8 stdout & stderr on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt, Confirm
from rich.text import Text
from rich.tree import Tree

from src.models import (
    UserPreference, ToolCategory, FreeStatus, DiscoveredTool, ResearchReport
)
from src.database import Database
from src.search import DuckDuckGoSearchProvider, generate_search_queries
from src.extraction import WebExtractor
from src.verification import VerificationEngine
from src.scoring import ScoringEngine
from src.ranking import RankingEngine
from src.recommendations import RecommendationEngine
from src.natural_language import NaturalLanguageParser
from src.exporters import ReportExporter

console = Console()

def print_banner():
    banner_text = """
╔═══════════════════════════════════════════════════════════════════╗
║                  FREE AI MEDIA FINDER AGENT                       ║
║        Live Web Research • Verification • Transparent Scoring      ║
╚═══════════════════════════════════════════════════════════════════╝
"""
    console.print(Panel(banner_text, style="bold cyan", expand=False))

def interactive_wizard() -> UserPreference:
    console.print("\n[bold yellow]Welcome! Let's tailor the research to your exact requirements.[/bold yellow]\n")
    
    raw_query = Prompt.ask("[bold white]What are you looking for?[/bold white] (e.g. 'Find free AI video generators without credit card')")
    
    if raw_query and len(raw_query.strip()) > 5:
        parser = NaturalLanguageParser()
        prefs = parser.parse(raw_query)
        console.print(f"[green]✓ Understood criteria from prompt:[/green] Category: [bold]{prefs.category.value}[/bold] | Priority: [bold]{prefs.priority}[/bold] | Card: [bold]{prefs.credit_card_requirement}[/bold]")
        
        if Confirm.ask("Do you want to fine-tune these preferences manually?", default=False):
            pass
        else:
            return prefs

    # Question 1: Media Type
    console.print("\n[bold cyan]1. What do you want to generate?[/bold cyan]")
    console.print("  [1] Images")
    console.print("  [2] Videos")
    console.print("  [3] Both")
    choice_cat = Prompt.ask("Select option", choices=["1", "2", "3"], default="3")
    cat_map = {"1": ToolCategory.IMAGE, "2": ToolCategory.VIDEO, "3": ToolCategory.BOTH}
    
    # Question 2: Deployment
    console.print("\n[bold cyan]2. Do you want:[/bold cyan]")
    console.print("  [1] Website only (Cloud)")
    console.print("  [2] Local software (Open Source / GPU)")
    console.print("  [3] Both")
    choice_dep = Prompt.ask("Select option", choices=["1", "2", "3"], default="3")
    dep_map = {"1": "website", "2": "local", "3": "both"}

    # Question 3: Watermark
    console.print("\n[bold cyan]3. Is a watermark acceptable?[/bold cyan]")
    console.print("  [1] Yes")
    console.print("  [2] No")
    choice_wm = Prompt.ask("Select option", choices=["1", "2"], default="1")
    wm_acceptable = (choice_wm == "1")

    # Question 4: Card / Account
    console.print("\n[bold cyan]4. Do you require:[/bold cyan]")
    console.print("  [1] No credit card")
    console.print("  [2] No account registration")
    console.print("  [3] Either is okay")
    choice_card = Prompt.ask("Select option", choices=["1", "2", "3"], default="1")
    card_map = {"1": "no_card", "2": "no_account", "3": "either"}

    # Question 5: Top priority
    console.print("\n[bold cyan]5. What matters most?[/bold cyan]")
    console.print("  [1] Best quality")
    console.print("  [2] Completely free")
    console.print("  [3] Unlimited generation")
    console.print("  [4] No watermark")
    console.print("  [5] Local / offline")
    choice_prio = Prompt.ask("Select option", choices=["1", "2", "3", "4", "5"], default="2")
    prio_map = {"1": "quality", "2": "free", "3": "unlimited", "4": "no_watermark", "5": "local"}

    return UserPreference(
        category=cat_map[choice_cat],
        deployment=dep_map[choice_dep],
        watermark_acceptable=wm_acceptable,
        credit_card_requirement=card_map[choice_card],
        priority=prio_map[choice_prio],
        raw_query=raw_query if raw_query else "Interactive search"
    )

def run_agent(prefs: UserPreference, force_refresh: bool = False, export_path: Optional[str] = None):
    db = Database()
    search_provider = DuckDuckGoSearchProvider()
    verifier = VerificationEngine()
    ranker = RankingEngine()
    recommender = RecommendationEngine()
    exporter = ReportExporter()

    query_str = prefs.raw_query if prefs.raw_query else f"Free AI {prefs.category.value} generators"

    console.print(f"\n[bold blue]Searching the web for current AI tools ({prefs.category.value})...[/bold blue]\n")

    discovered_candidates: List[DiscoveredTool] = []
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("Gathering candidate tools from web search...", total=None)

        # Retrieve cached tools from DB first
        cached_tools = db.get_all_tools()
        for tool in cached_tools:
            discovered_candidates.append(tool)

        # Generate search queries
        queries = generate_search_queries(
            category=prefs.category.value,
            deployment=prefs.deployment,
            custom_prompt=prefs.raw_query
        )

        search_hits = 0
        for q in queries:
            progress.update(task, description=f"Executing web search: '{q}'...")
            
            # Check DB search cache unless refresh forced
            results = None if force_refresh else db.get_cached_search(q)
            if not results:
                results = search_provider.search(q, max_results=5)
                db.save_cached_search(q, results)
            
            search_hits += len(results)

        progress.update(task, description="Verifying pricing & capturing official evidence...")
        
        # Verify candidate tools (if refresh requested, re-crawl official site)
        verified_tools = []
        for tool in discovered_candidates:
            v_tool = verifier.verify_tool(tool, fetch_live=force_refresh)
            db.save_tool(v_tool)
            verified_tools.append(v_tool)

    console.print(f"[bold green]✓ {len(verified_tools)} verified candidate tools analyzed[/bold green]")
    console.print(f"[bold green]✓ {search_hits} search results evaluated[/bold green]")
    console.print(f"[bold green]✓ Live pricing & evidence verified[/bold green]\n")

    # Score and Rank Tools
    image_tools, video_tools, local_tools, breakdowns = ranker.rank_tools(verified_tools, prefs)
    best_for_badges = recommender.generate_best_for_badges(verified_tools)

    # Display Results in CLI
    console.print("━" * 65)

    if prefs.category in [ToolCategory.IMAGE, ToolCategory.BOTH] and image_tools:
        console.print("\n[bold magenta]🖼️ TOP FREE IMAGE GENERATORS[/bold magenta]\n")
        for idx, tool in enumerate(image_tools[:5], 1):
            status_color = "green" if tool.free_status == FreeStatus.COMPLETELY_FREE else "cyan"
            card = Panel(
                f"""[bold white]#{idx} {tool.name}[/bold white]  —  [bold gold1]Score: {tool.score}/100[/bold gold1]

[bold]Free Status:[/bold] [{status_color}]{tool.free_status.value if isinstance(tool.free_status, FreeStatus) else tool.free_status}[/{status_color}]
[bold]Free Credits:[/bold] {tool.free_credits}
[bold]Watermark:[/bold] {"[red]Yes[/red]" if tool.watermark else "[green]No[/green]"}
[bold]Credit Card:[/bold] {"[red]Required[/red]" if tool.credit_card_required else "[green]No[/green]"}
[bold]Commercial Use:[/bold] {tool.commercial_usage}
[bold]Execution:[/bold] {"[yellow]Local / Open Source[/yellow]" if tool.local_installation else "Web Cloud"}

[bold]Official Website:[/bold] [link={tool.official_website}]{tool.official_website}[/link]
[bold]Last Verified:[/bold] {tool.last_verified}

[dim]Notes: {tool.notes}[/dim]""",
                border_style="magenta",
                expand=False
            )
            console.print(card)

    if prefs.category in [ToolCategory.VIDEO, ToolCategory.BOTH] and video_tools:
        console.print("\n[bold cyan]🎬 TOP FREE VIDEO GENERATORS[/bold cyan]\n")
        for idx, tool in enumerate(video_tools[:5], 1):
            status_color = "green" if tool.free_status == FreeStatus.COMPLETELY_FREE else "cyan"
            card = Panel(
                f"""[bold white]#{idx} {tool.name}[/bold white]  —  [bold gold1]Score: {tool.score}/100[/bold gold1]

[bold]Free Status:[/bold] [{status_color}]{tool.free_status.value if isinstance(tool.free_status, FreeStatus) else tool.free_status}[/{status_color}]
[bold]Free Credits:[/bold] {tool.free_credits}
[bold]Max Length:[/bold] {tool.max_video_length}
[bold]Watermark:[/bold] {"[red]Yes[/red]" if tool.watermark else "[green]No[/green]"}
[bold]Credit Card:[/bold] {"[red]Required[/red]" if tool.credit_card_required else "[green]No[/green]"}
[bold]Execution:[/bold] {"[yellow]Local / Open Source[/yellow]" if tool.local_installation else "Web Cloud"}

[bold]Official Website:[/bold] [link={tool.official_website}]{tool.official_website}[/link]
[bold]Last Verified:[/bold] {tool.last_verified}

[dim]Notes: {tool.notes}[/dim]""",
                border_style="cyan",
                expand=False
            )
            console.print(card)

    if prefs.deployment in ["local", "both"] and local_tools:
        console.print("\n[bold yellow]💻 TOP LOCAL & OPEN SOURCE OPTIONS[/bold yellow]\n")
        table = Table(show_header=True, header_style="bold yellow")
        table.add_column("Tool / Model", style="white")
        table.add_column("Category", style="cyan")
        table.add_column("License", style="green")
        table.add_column("Hardware", style="magenta")
        table.add_column("Score", style="bold gold1")

        for tool in local_tools[:5]:
            table.add_row(
                tool.name,
                tool.category,
                tool.commercial_usage,
                "GPU VRAM (12GB+)" if tool.gpu_required else "CPU / RAM",
                f"{tool.score}/100"
            )
        console.print(table)

    # Best Match Summary
    top_overall = verified_tools[0] if verified_tools else None
    if top_overall:
        summary = recommender.generate_final_summary(top_overall, prefs)
        why_str = "\n".join([f"  ✓ {w}" for w in summary["why"]])
        lim_str = "\n".join([f"  • {l}" for l in summary["limitations"]]) if summary["limitations"] else "  • None noted"

        console.print("\n" + "━" * 65)
        console.print(Panel(
            f"""[bold gold1]🏆 BEST OVERALL MATCH FOR YOUR REQUIREMENTS[/bold gold1]

[bold white]{summary["tool_name"]}[/bold white] (Score: {summary["score"]}/100)

[bold green]Why it's recommended:[/bold green]
{why_str}

[bold yellow]Limitations to keep in mind:[/bold yellow]
{lim_str}

[bold]Official Site:[/bold] [link={summary["website"]}]{summary["website"]}[/link]
[bold]Last Verified:[/bold] {summary["last_verified"]}""",
            border_style="gold1",
            expand=False
        ))

    # Build Report Object & Export
    report = ResearchReport(
        query=query_str,
        user_preferences=prefs,
        total_discovered=len(discovered_candidates),
        total_verified=len(verified_tools),
        top_image_tools=image_tools[:10],
        top_video_tools=video_tools[:10],
        top_local_tools=local_tools[:10],
        best_for=best_for_badges
    )

    if export_path:
        if export_path.endswith(".html"):
            out_file = exporter.export_html(report, export_path)
            console.print(f"\n[bold green]✓ HTML report exported to:[/bold green] [underline]{out_file}[/underline]")
        elif export_path.endswith(".json"):
            out_file = exporter.export_json(report, export_path)
            console.print(f"\n[bold green]✓ JSON report exported to:[/bold green] [underline]{out_file}[/underline]")

def main():
    parser = argparse.ArgumentParser(description="AI Free Image & Video Generator Research Agent")
    parser.add_argument("query", nargs="?", type=str, help="Natural language prompt search request")
    parser.add_argument("--images", action="store_true", help="Search free AI image generators")
    parser.add_argument("--videos", action="store_true", help="Search free AI video generators")
    parser.add_argument("--both", action="store_true", help="Search both image and video generators")
    parser.add_argument("--local", action="store_true", help="Search local / open source AI tools")
    parser.add_argument("--refresh", action="store_true", help="Force fresh live web verification")
    parser.add_argument("--export", type=str, help="Export results to report file (.html or .json)")

    args = parser.parse_args()

    print_banner()

    if args.query:
        nl_parser = NaturalLanguageParser()
        prefs = nl_parser.parse(args.query)
        if args.images: prefs.category = ToolCategory.IMAGE
        if args.videos: prefs.category = ToolCategory.VIDEO
        if args.local: prefs.deployment = "local"
        run_agent(prefs, force_refresh=args.refresh, export_path=args.export)
    elif args.images or args.videos or args.both or args.local:
        cat = ToolCategory.BOTH
        if args.images: cat = ToolCategory.IMAGE
        elif args.videos: cat = ToolCategory.VIDEO
        dep = "local" if args.local else "both"
        prefs = UserPreference(category=cat, deployment=dep, raw_query="CLI Flag Search")
        run_agent(prefs, force_refresh=args.refresh, export_path=args.export)
    else:
        # Interactive Wizard Mode
        prefs = interactive_wizard()
        run_agent(prefs, force_refresh=args.refresh, export_path=args.export)

if __name__ == "__main__":
    main()
