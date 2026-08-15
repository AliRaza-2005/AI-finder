import json
import os
from typing import List, Dict, Any
from src.models import ResearchReport, DiscoveredTool, FreeStatus

class ReportExporter:
    def export_json(self, report: ResearchReport, output_path: str = "reports/report.json"):
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report.model_dump_json(indent=2))
        return output_path

    def export_html(self, report: ResearchReport, output_path: str = "reports/report.html"):
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Build HTML content
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Free Media Research Report</title>
    <style>
        :root {{
            --bg-primary: #0f172a;
            --bg-card: #1e293b;
            --text-primary: #f8fafc;
            --text-secondary: #94a3b8;
            --accent: #6366f1;
            --accent-hover: #4f46e5;
            --success: #10b981;
            --warning: #f59e0b;
            --border: #334155;
        }}
        body {{
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            background-color: var(--bg-primary);
            color: var(--text-primary);
            margin: 0;
            padding: 2rem;
            line-height: 1.6;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        header {{
            border-bottom: 1px solid var(--border);
            padding-bottom: 1.5rem;
            margin-bottom: 2rem;
        }}
        h1 {{
            font-size: 2.2rem;
            margin-bottom: 0.5rem;
            background: linear-gradient(135deg, #818cf8 0%, #c084fc 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .meta {{
            color: var(--text-secondary);
            font-size: 0.95rem;
        }}
        .badge {{
            display: inline-block;
            padding: 0.25rem 0.6rem;
            border-radius: 9999px;
            font-size: 0.8rem;
            font-weight: 600;
            margin-right: 0.5rem;
        }}
        .badge-free {{ background-color: rgba(16, 185, 129, 0.2); color: #34d399; border: 1px solid #10b981; }}
        .badge-tier {{ background-color: rgba(99, 102, 241, 0.2); color: #a5b4fc; border: 1px solid #6366f1; }}
        .badge-trial {{ background-color: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid #f59e0b; }}
        .badge-watermark {{ background-color: rgba(239, 68, 68, 0.2); color: #fca5a5; border: 1px solid #ef4444; }}
        
        .section-title {{
            font-size: 1.5rem;
            margin-top: 2.5rem;
            margin-bottom: 1rem;
            border-left: 4px solid var(--accent);
            padding-left: 0.75rem;
        }}
        
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
            gap: 1.5rem;
        }}
        .card {{
            background-color: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
            transition: transform 0.2s;
        }}
        .card:hover {{
            transform: translateY(-2px);
            border-color: var(--accent);
        }}
        .card-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1rem;
        }}
        .tool-name {{
            font-size: 1.25rem;
            font-weight: 700;
            color: #fff;
        }}
        .tool-score {{
            font-size: 1.2rem;
            font-weight: 800;
            color: #818cf8;
            background: rgba(99, 102, 241, 0.15);
            padding: 0.2rem 0.6rem;
            border-radius: 8px;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 1rem;
            background: var(--bg-card);
            border-radius: 8px;
            overflow: hidden;
        }}
        th, td {{
            padding: 0.75rem 1rem;
            text-align: left;
            border-bottom: 1px solid var(--border);
        }}
        th {{
            background-color: #0f172a;
            color: var(--text-secondary);
            font-weight: 600;
        }}
        tr:hover {{
            background-color: rgba(255, 255, 255, 0.02);
        }}
        .evidence-box {{
            background: rgba(0,0,0,0.3);
            border-left: 3px solid var(--accent);
            padding: 0.75rem;
            font-size: 0.85rem;
            margin-top: 0.75rem;
            border-radius: 4px;
            color: #cbd5e1;
        }}
        a {{ color: #818cf8; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>AI Free Media Generator Report</h1>
            <div class="meta">
                Query: <strong>"{report.query}"</strong> |
                Generated: {report.timestamp} |
                Total Verified Tools: {report.total_verified}
            </div>
        </header>

        <div class="section-title">🏆 Key Recommendations</div>
        <div class="grid">
"""
        for badge_name, tool in report.best_for.items():
            if tool:
                html += f"""
            <div class="card">
                <div class="card-header">
                    <span class="tool-name">{badge_name}</span>
                    <span class="tool-score">{tool.score}/100</span>
                </div>
                <h3 style="margin:0 0 0.5rem 0;"><a href="{tool.official_website}" target="_blank">{tool.name}</a></h3>
                <p style="color: var(--text-secondary); font-size:0.9rem; margin-bottom:0.8rem;">{tool.notes}</p>
                <div>
                    <span class="badge badge-tier">{tool.free_status.value if isinstance(tool.free_status, FreeStatus) else tool.free_status}</span>
                    <span class="badge badge-free">Card: {"No" if not tool.credit_card_required else "Yes"}</span>
                    {"<span class='badge badge-watermark'>Watermark</span>" if tool.watermark else "<span class='badge badge-free'>No Watermark</span>"}
                </div>
            </div>
"""

        # Comparison Tables
        def build_table(tools_list: List[DiscoveredTool], title: str):
            if not tools_list:
                return ""
            tbl = f"""
        <div class="section-title">{title}</div>
        <table>
            <thead>
                <tr>
                    <th>Tool Name</th>
                    <th>Category</th>
                    <th>Free Status</th>
                    <th>Free Credits / Limits</th>
                    <th>Watermark</th>
                    <th>No Card</th>
                    <th>Local</th>
                    <th>Verified</th>
                    <th>Score</th>
                </tr>
            </thead>
            <tbody>
"""
            for t in tools_list:
                tbl += f"""
                <tr>
                    <td><strong><a href="{t.official_website}" target="_blank">{t.name}</a></strong><br><small style="color:#94a3b8">{t.platform}</small></td>
                    <td>{t.category}</td>
                    <td><span class="badge badge-tier">{t.free_status.value if isinstance(t.free_status, FreeStatus) else t.free_status}</span></td>
                    <td>{t.free_credits}</td>
                    <td>{"⚠️ Yes" if t.watermark else "✓ No"}</td>
                    <td>{"✓ Yes" if not t.credit_card_required else "❌ Required"}</td>
                    <td>{"💻 Local" if t.local_installation else "☁️ Web"}</td>
                    <td><small>{t.last_verified}</small></td>
                    <td><strong style="color:#818cf8">{t.score}/100</strong></td>
                </tr>
"""
            tbl += "</tbody></table>"
            return tbl

        html += build_table(report.top_image_tools, "🖼️ Free Image Generators Comparison")
        html += build_table(report.top_video_tools, "🎬 Free Video Generators Comparison")
        html += build_table(report.top_local_tools, "💻 Local & Open Source AI Comparison")

        html += """
    </div>
</body>
</html>
"""

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        return output_path
