#!/usr/bin/env python3

import os
import json
import subprocess
from datetime import datetime

DATA_DIR = "data"


# ----------------------------
# Utility helpers
# ----------------------------

def run_cmd(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, text=True).strip()
    except subprocess.CalledProcessError:
        return ""


# ----------------------------
# Boot time
# ----------------------------

def get_boot_time():
    raw = run_cmd("sysctl -n kern.boottime")

    # Example:
    # { sec = 1767786072, usec = 854278 } Wed Jan  7 17:11:12 2026
    parts = raw.split()
    timestamp = int(parts[3].strip(","))

    return {
        "raw": raw,
        "timestamp": timestamp,
        "datetime": datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
    }


# ----------------------------
# Uptime
# ----------------------------

def get_uptime():
    seconds = int(float(run_cmd("sysctl -n kern.boottime | awk '{print $4}' | tr -d ','")))
    now = int(datetime.now().timestamp())
    uptime_sec = now - seconds

    h = uptime_sec // 3600
    m = (uptime_sec % 3600) // 60
    s = uptime_sec % 60

    return {
        "seconds": uptime_sec,
        "formatted": f"{h}h {m}m {s}s"
    }


# ----------------------------
# System info
# ----------------------------

def get_system_info():
    return {
        "macos_version": run_cmd("sw_vers -productVersion"),
        "hardware_model": run_cmd("sysctl -n hw.model"),
        "cpu": run_cmd("sysctl -n machdep.cpu.brand_string")
    }


# ----------------------------
# Launch Daemons
# ----------------------------

def get_launch_daemons():
    path = "/System/Library/LaunchDaemons"
    files = []

    if os.path.exists(path):
        for f in os.listdir(path):
            if f.endswith(".plist"):
                files.append(f)

    return files


# ----------------------------
# Launch Agents
# ----------------------------

def get_launch_agents():
    paths = [
        "/System/Library/LaunchAgents",
        os.path.expanduser("~/Library/LaunchAgents")
    ]

    files = []

    for path in paths:
        if os.path.exists(path):
            for f in os.listdir(path):
                if f.endswith(".plist"):
                    files.append(f)

    return files


# ----------------------------
# Loaded launchctl services
# ----------------------------

def get_loaded_services():
    output = run_cmd("launchctl list")
    lines = output.splitlines()

    # Ignore header
    return max(len(lines) - 1, 0)


# ----------------------------
# Running processes
# ----------------------------

def get_running_processes():
    output = run_cmd("ps -axo pid,etime,comm | head -n 20")
    processes = []

    for line in output.splitlines()[1:]:
        parts = line.split(None, 2)
        if len(parts) == 3:
            processes.append({
                "pid": parts[0],
                "elapsed": parts[1],
                "name": parts[2]
            })

    return processes


# ----------------------------
# Disk IO
# ----------------------------

def get_disk_io():
    return run_cmd("iostat -d 1 2 | tail -n 2")


# ----------------------------
# MAIN COLLECTOR
# ----------------------------

def collect():
    os.makedirs(DATA_DIR, exist_ok=True)

    launch_daemons = get_launch_daemons()
    launch_agents = get_launch_agents()

    data = {
        "collection_time": datetime.now().isoformat(),
        "boot_time": get_boot_time(),
        "uptime": get_uptime(),
        "system_info": get_system_info(),

        "launch_daemons_count": len(launch_daemons),
        "launch_daemons": launch_daemons[:10],

        "launch_agents_count": len(launch_agents),
        "launch_agents": launch_agents[:10],

        "running_processes": get_running_processes(),
        "disk_io": get_disk_io(),
        "loaded_services": get_loaded_services()
    }

    filename = f"{DATA_DIR}/boot_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(filename, "w") as f:
        json.dump(data, f, indent=2)

    print(f"✅ Boot data collected: {filename}")


if __name__ == "__main__":
    collect()
