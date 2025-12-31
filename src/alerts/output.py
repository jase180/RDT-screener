"""
Alert output formatting utilities.
Provides various ways to format and export alerts.
"""

import json
import csv
from typing import List, Dict
from datetime import datetime
import os

from src.alerts.alert_engine import Alert


def alerts_to_json(alerts: List[Alert], pretty: bool = True) -> str:
    """
    Convert alerts to JSON string.

    Args:
        alerts: List of Alert objects
        pretty: If True, format with indentation

    Returns:
        JSON string
    """
    data = [alert.to_dict() for alert in alerts]

    if pretty:
        return json.dumps(data, indent=2)
    else:
        return json.dumps(data)


def alerts_to_csv(alerts: List[Alert], filepath: str):
    """
    Export alerts to CSV file.

    Args:
        alerts: List of Alert objects
        filepath: Output file path
    """
    if not alerts:
        return

    # Flatten metrics into columns
    rows = []
    for alert in alerts:
        row = {
            "symbol": alert.symbol,
            "alert_type": alert.alert_type.value,
            "timestamp": alert.timestamp.isoformat(),
            "priority": alert.priority,
            "message": alert.message
        }
        # Add key metrics as separate columns
        for key, value in alert.metrics.items():
            row[f"metric_{key}"] = value

        rows.append(row)

    # Write CSV
    if rows:
        fieldnames = rows[0].keys()
        with open(filepath, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)


def alerts_to_markdown(alerts: List[Alert]) -> str:
    """
    Format alerts as Markdown.

    Args:
        alerts: List of Alert objects

    Returns:
        Markdown string
    """
    if not alerts:
        return "No alerts generated.\n"

    lines = []
    lines.append("# Trading Alerts\n")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append("---\n")

    # Group by priority
    by_priority = {}
    for alert in alerts:
        if alert.priority not in by_priority:
            by_priority[alert.priority] = []
        by_priority[alert.priority].append(alert)

    # Output each priority group
    for priority in sorted(by_priority.keys()):
        priority_name = {1: "High", 2: "Medium", 3: "Low"}.get(priority, f"P{priority}")
        lines.append(f"## {priority_name} Priority\n")

        for alert in by_priority[priority]:
            lines.append(f"### {alert.symbol} - {alert.alert_type.value}\n")
            lines.append(f"{alert.message}\n")
            lines.append(f"**Time:** {alert.timestamp.strftime('%H:%M:%S')}\n")

            # Key metrics
            lines.append("\n**Metrics:**\n")
            for key, value in alert.metrics.items():
                if isinstance(value, float):
                    lines.append(f"- {key}: {value:.2f}\n")
                else:
                    lines.append(f"- {key}: {value}\n")

            lines.append("\n---\n")

    return "".join(lines)


def alerts_to_html(alerts: List[Alert]) -> str:
    """
    Format alerts as HTML.

    Args:
        alerts: List of Alert objects

    Returns:
        HTML string
    """
    if not alerts:
        return "<p>No alerts generated.</p>"

    html = []
    html.append("<html><head><style>")
    html.append("body { font-family: Arial, sans-serif; margin: 20px; }")
    html.append(".alert { border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }")
    html.append(".priority-1 { border-left: 5px solid #ff0000; }")
    html.append(".priority-2 { border-left: 5px solid #ff9900; }")
    html.append(".priority-3 { border-left: 5px solid #ffcc00; }")
    html.append(".symbol { font-size: 18px; font-weight: bold; }")
    html.append(".metrics { background: #f5f5f5; padding: 10px; margin-top: 10px; }")
    html.append("</style></head><body>")

    html.append(f"<h1>Trading Alerts</h1>")
    html.append(f"<p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>")

    for alert in alerts:
        html.append(f'<div class="alert priority-{alert.priority}">')
        html.append(f'<div class="symbol">{alert.symbol}</div>')
        html.append(f'<div><strong>{alert.alert_type.value}</strong></div>')
        html.append(f'<div>{alert.message}</div>')
        html.append(f'<div><small>{alert.timestamp.strftime("%H:%M:%S")}</small></div>')

        html.append('<div class="metrics">')
        html.append('<strong>Metrics:</strong><br>')
        for key, value in alert.metrics.items():
            if isinstance(value, float):
                html.append(f'{key}: {value:.2f}<br>')
            else:
                html.append(f'{key}: {value}<br>')
        html.append('</div>')

        html.append('</div>')

    html.append("</body></html>")

    return "".join(html)


def save_results_summary(results: Dict, filepath: str):
    """
    Save a text summary of results.

    Args:
        results: Results dictionary from screener
        filepath: Output file path
    """
    lines = []
    lines.append("=" * 80)
    lines.append("RDT SCREENER SUMMARY")
    lines.append("=" * 80)
    lines.append(f"Timestamp: {results['timestamp']}")
    lines.append("")

    # Market condition
    mc = results.get("market_condition", {})
    status = "FAVORABLE" if mc.get("favorable") else "UNFAVORABLE"
    lines.append(f"Market Condition: {status}")

    if mc.get("reasons"):
        for reason in mc["reasons"]:
            lines.append(f"  - {reason}")
    lines.append("")

    # Summary stats
    summary = results.get("summary", {})
    lines.append("Statistics:")
    lines.append(f"  Symbols scanned: {summary.get('symbols_scanned', 0)}")
    lines.append(f"  Outperformers: {summary.get('outperformers', 0)}")
    lines.append(f"  Alerts generated: {summary.get('alerts', 0)}")
    lines.append("")

    # Top performers
    rs_list = results.get("relative_strength", [])
    if rs_list:
        lines.append("Top Relative Strength:")
        for rs in rs_list[:10]:
            lines.append(f"  {rs['symbol']}: {rs['rs_score']:+.2f}%")
        lines.append("")

    # Alerts
    alerts = results.get("alerts", [])
    if alerts:
        lines.append("Alerts:")
        for alert in alerts:
            lines.append(f"  [P{alert['priority']}] {alert['symbol']} - {alert['alert_type']}")
            lines.append(f"      {alert['message']}")
        lines.append("")

    lines.append("=" * 80)

    # Write to file
    with open(filepath, 'w') as f:
        f.write("\n".join(lines))


class AlertLogger:
    """
    Persistent logger for alerts across multiple scans.
    Useful for tracking alert history and patterns.
    """

    def __init__(self, log_dir: str = "alert_logs"):
        """
        Initialize alert logger.

        Args:
            log_dir: Directory to store log files
        """
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)

    def log_alerts(self, alerts: List[Alert], session_id: str = None):
        """
        Log alerts to persistent storage.

        Args:
            alerts: List of alerts to log
            session_id: Optional session identifier
        """
        if not alerts:
            return

        session_id = session_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(self.log_dir, f"alerts_{session_id}.json")

        data = {
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "count": len(alerts),
            "alerts": [alert.to_dict() for alert in alerts]
        }

        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

    def get_alert_history(self, symbol: str = None, days: int = 7) -> List[Dict]:
        """
        Retrieve alert history.

        Args:
            symbol: Filter by symbol (optional)
            days: Number of days to look back

        Returns:
            List of historical alerts
        """
        # Implementation would scan log files and filter
        # Left as exercise for future enhancement
        pass
