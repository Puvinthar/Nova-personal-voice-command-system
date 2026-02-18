"""
health.py – Windows System Health module.
Uses *psutil* to report CPU, RAM, Disk, and Battery stats.
"""

from __future__ import annotations

import logging
import platform
import psutil

logger = logging.getLogger(__name__)


def cpu_report() -> str:
    """Return a human-readable CPU summary."""
    freq = psutil.cpu_freq()
    freq_str = f"{freq.current:.0f} MHz" if freq else "N/A"
    usage = psutil.cpu_percent(interval=1)
    cores_physical = psutil.cpu_count(logical=False)
    cores_logical = psutil.cpu_count(logical=True)
    return (
        f"CPU usage is {usage}%. "
        f"Frequency: {freq_str}. "
        f"Cores: {cores_physical} physical, {cores_logical} logical."
    )


def ram_report() -> str:
    """Return a human-readable RAM summary."""
    mem = psutil.virtual_memory()
    used_gb = mem.used / (1024 ** 3)
    total_gb = mem.total / (1024 ** 3)
    return (
        f"RAM usage is {mem.percent}%. "
        f"{used_gb:.1f} GB used out of {total_gb:.1f} GB."
    )


def disk_report() -> str:
    """Return a human-readable disk summary for all fixed drives."""
    lines: list[str] = []
    for part in psutil.disk_partitions():
        # skip removable / network drives
        if "fixed" not in part.opts.lower() and "rw" not in part.opts.lower():
            continue
        try:
            usage = psutil.disk_usage(part.mountpoint)
            free_gb = usage.free / (1024 ** 3)
            total_gb = usage.total / (1024 ** 3)
            lines.append(
                f"Drive {part.device}: {usage.percent}% used, "
                f"{free_gb:.1f} GB free of {total_gb:.1f} GB."
            )
        except PermissionError:
            continue
    return " ".join(lines) if lines else "No fixed drives detected."


def battery_report() -> str:
    """Return battery status or a note that no battery is present."""
    bat = psutil.sensors_battery()
    if bat is None:
        return "No battery detected (desktop PC)."
    plug = "plugged in" if bat.power_plugged else "on battery"
    secs = bat.secsleft
    if secs == psutil.POWER_TIME_UNLIMITED:
        time_left = "charging"
    elif secs == psutil.POWER_TIME_UNKNOWN:
        time_left = "unknown time remaining"
    else:
        hrs, remainder = divmod(secs, 3600)
        mins = remainder // 60
        time_left = f"{int(hrs)}h {int(mins)}m remaining"
    return f"Battery is at {bat.percent:.0f}%, {plug}, {time_left}."


def full_health_report() -> str:
    """Aggregate every sub-report into a single overview string."""
    sections = [
        cpu_report(),
        ram_report(),
        disk_report(),
        battery_report(),
    ]
    report = " ".join(sections)
    logger.info("Health report generated.")
    return report


def system_info() -> str:
    """Return basic OS / platform info via the platform module."""
    uname = platform.uname()
    return (
        f"System: {uname.system} {uname.release} ({uname.version}). "
        f"Machine: {uname.machine}. Node: {uname.node}."
    )
