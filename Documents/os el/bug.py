#!/usr/bin/env python3
"""
Boot Bug Detector
Detects system-level bugs using boot behavior analysis.
"""

import json
import os
import glob
import statistics
from datetime import datetime

class BootBugAnalyzer:

    def __init__(self):
        self.boot_records = []
        self.detected_bugs = []

    # --------------------------------------------------
    # DATA LOADING
    # --------------------------------------------------
    def load_data(self):
        files = sorted(glob.glob("data/boot_data_*.json"))
        if not files:
            print("❌ No boot data found. Run collector.py after boot.")
            return False

        for f in files:
            with open(f, "r") as file:
                self.boot_records.append(json.load(file))

        print(f"✅ Loaded {len(self.boot_records)} boot records")
        return True

    # --------------------------------------------------
    # BUG 1: RESOURCE LEAK BUG
    # --------------------------------------------------
    def detect_resource_leak(self):
        print("\n🔍 Detecting Resource Leak Bugs...")

        service_counts = [
            r["launch_daemons_count"] + r["launch_agents_count"]
            for r in self.boot_records
        ]

        increase = service_counts[-1] - service_counts[0]

        if increase >= 30:
            self.detected_bugs.append({
                "bug_type": "Resource Leak Bug",
                "confidence": "High",
                "evidence": f"Service count increased by {increase}",
                "impact": "Slower boot & memory pressure",
                "possible_causes": [
                    "Improper app uninstall",
                    "Background updater accumulation",
                    "Orphan LaunchAgents"
                ]
            })
            print(f"⚠️ Resource leak detected (+{increase} services)")
        else:
            print("✅ No major service leak detected")

    # --------------------------------------------------
    # BUG 2: STARTUP REGRESSION BUG
    # --------------------------------------------------
    def detect_regression(self):
        print("\n🔍 Detecting Startup Regression Bugs...")

        if len(self.boot_records) < 3:
            print("ℹ️ Need at least 3 boots to detect regression")
            return

        service_counts = [
            r["launch_daemons_count"] + r["launch_agents_count"]
            for r in self.boot_records
        ]

        if service_counts[-1] - service_counts[-2] >= 15:
            self.detected_bugs.append({
                "bug_type": "Startup Regression Bug",
                "confidence": "Medium",
                "evidence": "Sudden spike in service count between boots",
                "impact": "Unexpected boot delay",
                "possible_causes": [
                    "Recent app install/update",
                    "OS update regression",
                    "New background service"
                ]
            })
            print("⚠️ Regression bug detected")
        else:
            print("✅ No startup regression detected")

    # --------------------------------------------------
    # BUG 3: MISCONFIGURATION BUG
    # --------------------------------------------------
    def detect_misconfiguration(self):
        print("\n🔍 Detecting Startup Misconfiguration Bugs...")

        latest = self.boot_records[-1]
        services = latest.get("launch_agents", []) + latest.get("launch_daemons", [])

        vendor_counter = {}
        for s in services:
            vendor = s.split(".")[1] if "." in s else "unknown"
            vendor_counter[vendor] = vendor_counter.get(vendor, 0) + 1

        noisy_vendors = {k: v for k, v in vendor_counter.items() if v >= 5}

        if noisy_vendors:
            self.detected_bugs.append({
                "bug_type": "Startup Misconfiguration Bug",
                "confidence": "Medium",
                "evidence": f"Multiple agents from same vendor: {noisy_vendors}",
                "impact": "Redundant startup tasks",
                "possible_causes": [
                    "Duplicate updaters",
                    "Incomplete uninstall",
                    "Vendor helper misuse"
                ]
            })
            print(f"⚠️ Misconfiguration detected: {noisy_vendors}")
        else:
            print("✅ No major misconfiguration detected")

    # --------------------------------------------------
    # BUG 4: ML-STYLE ANOMALY (Z-SCORE)
    # --------------------------------------------------
    def detect_ml_anomaly(self):
        print("\n🤖 ML-Based Anomaly Detection...")

        if len(self.boot_records) < 5:
            print("ℹ️ Not enough data for ML anomaly detection")
            return

        counts = [
            r["launch_daemons_count"] + r["launch_agents_count"]
            for r in self.boot_records
        ]

        mean = statistics.mean(counts)
        std = statistics.stdev(counts)
        latest = counts[-1]

        if std == 0:
            print("ℹ️ No variance in data yet")
            return

        z = (latest - mean) / std

        if abs(z) > 2:
            self.detected_bugs.append({
                "bug_type": "Behavioral Anomaly Bug (ML)",
                "confidence": "High",
                "evidence": f"Z-score = {z:.2f}",
                "impact": "Abnormal startup behavior",
                "possible_causes": [
                    "Unexpected background service",
                    "Corrupted launch config",
                    "Malfunctioning updater"
                ]
            })
            print(f"⚠️ ML anomaly detected (Z={z:.2f})")
        else:
            print("✅ ML analysis: Normal behavior")

    # --------------------------------------------------
    # REPORT
    # --------------------------------------------------
    def generate_report(self):
        print("\n" + "=" * 60)
        print("🪲 BOOT BUG DETECTION REPORT")
        print("=" * 60)

        if not self.detected_bugs:
            print("✅ No critical bugs detected")
        else:
            for i, bug in enumerate(self.detected_bugs, 1):
                print(f"\n🐞 Bug #{i}: {bug['bug_type']}")
                print(f"   Confidence: {bug['confidence']}")
                print(f"   Evidence: {bug['evidence']}")
                print(f"   Impact: {bug['impact']}")
                print("   Possible Causes:")
                for c in bug["possible_causes"]:
                    print(f"     • {c}")

        os.makedirs("reports", exist_ok=True)
        fname = f"reports/boot_bug_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        with open(fname, "w") as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "bugs": self.detected_bugs
            }, f, indent=2)

        print(f"\n💾 Report saved to {fname}")

    # --------------------------------------------------
    # PIPELINE
    # --------------------------------------------------
    def run(self):
        print("🚀 Boot Bug Detector Starting...")
        if not self.load_data():
            return

        self.detect_resource_leak()
        self.detect_regression()
        self.detect_misconfiguration()
        self.detect_ml_anomaly()
        self.generate_report()

# --------------------------------------------------
# MAIN
# --------------------------------------------------
if __name__ == "__main__":
    BootBugAnalyzer().run()

