#!/usr/bin/env python3
"""
Data-Aware Boot Data Collector
Supports macOS, Windows, and Linux
"""

import platform
import subprocess
import json
import os
import psutil
from datetime import datetime

# --------------------------------------------------
# OS DETECTION
# --------------------------------------------------
OS_TYPE = platform.system()

# --------------------------------------------------
# COMMON FUNCTIONS
# --------------------------------------------------

def get_boot_time():
    boot_ts = int(psutil.boot_time())
    return {
        "timestamp": boot_ts,
        "datetime": datetime.fromtimestamp(boot_ts).strftime("%Y-%m-%d %H:%M:%S")
    }

def get_uptime():
    uptime_sec = int(datetime.now().timestamp() - psutil.boot_time())
    h = uptime_sec // 3600
    m = (uptime_sec % 3600) // 60
    s = uptime_sec % 60
    return {
        "seconds": uptime_sec,
        "formatted": f"{h}h {m}m {s}s"
    }

def get_system_info():
    return {
        "os": OS_TYPE,
        "os_version": platform.platform(),
        "cpu": platform.processor(),
        "cores": psutil.cpu_count(logical=True)
    }

def get_running_processes(limit=20):
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'create_time']):
        try:
            processes.append({
                "pid": proc.info['pid'],
                "name": proc.info['name'],
                "started": datetime.fromtimestamp(
                    proc.info['create_time']
                ).strftime("%H:%M:%S")
            })
        except Exception:
            pass
    return processes[:limit]

def get_disk_io():
    io = psutil.disk_io_counters()
    if not io:
        return None
    return {
        "read_mb": round(io.read_bytes / (1024**2), 2),
        "write_mb": round(io.write_bytes / (1024**2), 2)
    }

# --------------------------------------------------
# OS-SPECIFIC SERVICE COLLECTION
# --------------------------------------------------

def get_services_macos():
    services = []

    paths = [
        "/Library/LaunchDaemons",
        "/System/Library/LaunchDaemons",
        "/Library/LaunchAgents",
        os.path.expanduser("~/Library/LaunchAgents")
    ]

    for path in paths:
        if os.path.exists(path):
            for f in os.listdir(path):
                if f.endswith(".plist"):
                    services.append(f)

    return services


def get_services_windows():
    services = []
    try:
        result = subprocess.run(
            ["sc", "query", "state=", "all"],
            capture_output=True,
            text=True
        )
        for line in result.stdout.splitlines():
            if "SERVICE_NAME" in line:
                services.append(line.split(":")[1].strip())
    except Exception:
        pass
    return services


def get_services_linux():
    services = []
    try:
        result = subprocess.run(
            ["systemctl", "list-unit-files", "--type=service", "--no-pager"],
            capture_output=True,
            text=True
        )
        for line in result.stdout.splitlines():
            if ".service" in line:
                services.append(line.split()[0])
    except Exception:
        pass
    return services


def get_services():
    if OS_TYPE == "Darwin":
        return get_services_macos()
    elif OS_TYPE == "Windows":
        return get_services_windows()
    elif OS_TYPE == "Linux":
        return get_services_linux()
    else:
        return []

# --------------------------------------------------
# SAVE DATA
# --------------------------------------------------

def save_data(data):
    os.makedirs("data", exist_ok=True)
    filename = f"data/boot_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)
    print(f"\n✅ Data saved to {filename}")

# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():
    print("🚀 Cross-Platform Boot Data Collector")
    print("=" * 60)
    print(f"🖥️  Detected OS: {OS_TYPE}")

    services = get_services()

    boot_data = {
        "collection_time": datetime.now().isoformat(),
        "boot_time": get_boot_time(),
        "uptime": get_uptime(),
        "system_info": get_system_info(),
        "service_count": len(services),
        "services": services[:10],   # sample
        "running_processes": get_running_processes(),
        "disk_io": get_disk_io()
    }

    print("\n📊 Summary")
    print(f"  Services detected: {boot_data['service_count']}")
    print(f"  Uptime: {boot_data['uptime']['formatted']}")
    print(f"  CPU: {boot_data['system_info']['cpu']}")

    save_data(boot_data)

    print("\n✨ Data collection complete!")

if __name__ == "__main__":
    main()
