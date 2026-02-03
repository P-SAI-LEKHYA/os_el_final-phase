#!/usr/bin/env python3
"""
Boot Anomaly Analyzer v3 - Enhanced with ML & Visualization
Analyzes boot data, detects anomalies, generates suggestions,
and visualizes boot trends over time.
"""

import json
import os
import glob
from datetime import datetime
import statistics
import matplotlib.pyplot as plt

class BootAnalyzer:
    def __init__(self):
        self.data_files = []
        self.boot_records = []
        self.anomalies = []
        self.suggestions = []

    def load_data(self):
        print("📂 Loading boot data files...")
        self.data_files = glob.glob('data/boot_data_*.json')
        if not self.data_files:
            print("❌ No data files found! Run collector.py first.")
            return False
        print(f"✅ Found {len(self.data_files)} boot record(s)")
        for filepath in self.data_files:
            try:
                with open(filepath, 'r') as f:
                    self.boot_records.append(json.load(f))
            except Exception as e:
                print(f"⚠️ Error loading {filepath}: {e}")
        return True

    def analyze_service_count(self):
        print("\n🔍 Analyzing service counts...")
        latest = self.boot_records[-1]
        daemon_count = latest.get('launch_daemons_count', 0)
        agent_count = latest.get('launch_agents_count', 0)
        total_services = daemon_count + agent_count
        print(f"   System Services: {daemon_count}")
        print(f"   User Services: {agent_count}")
        print(f"   Total Services: {total_services}")

        if total_services > 600:
            severity = "🔴 CRITICAL"
            self.anomalies.append({
                'type': 'excessive_services',
                'severity': 'critical',
                'message': f'Extremely high service count: {total_services}',
                'impact': 'Major boot delay (30-60+ seconds)'
            })
            self.suggestions.append({
                'priority': 'high',
                'category': 'services',
                'title': 'Remove Unnecessary Services',
                'description': f'You have {total_services} services - above normal (200-300)',
                'actions': [
                    'Review and remove unused applications',
                    'Check for old Java, Adobe, Microsoft updaters',
                    'Disable unneeded services in System Preferences'
                ]
            })
        elif total_services > 400:
            severity = "🟡 WARNING"
            self.anomalies.append({
                'type': 'high_services',
                'severity': 'warning',
                'message': f'High service count: {total_services}',
                'impact': 'Moderate boot delay (10-30 seconds)'
            })
            self.suggestions.append({
                'priority': 'medium',
                'category': 'services',
                'title': 'Optimize Service Count',
                'description': f'You have {total_services} services (normal 200-300)',
                'actions': [
                    'Review launch agents in ~/Library/LaunchAgents',
                    'Uninstall unused apps',
                    'Check for duplicate/updaters'
                ]
            })
        else:
            severity = "🟢 GOOD"
            print(f"   Status: {severity} - Service count healthy")
            return
        print(f"   Status: {severity}")

    def analyze_suspicious_services(self):
        print("\n🔍 Scanning for problematic services...")
        latest = self.boot_records[-1]
        all_services = latest.get('launch_daemons', []) + latest.get('launch_agents', [])
        suspicious_patterns = {
            'java': 'Java auto-updater (often unnecessary)',
            'adobe': 'Adobe updaters (can be disabled)',
            'microsoft': 'Microsoft auto-update services',
            'google': 'Google updater services',
            'dropbox': 'Dropbox sync (can delay start)',
            'creative.cloud': 'Adobe Creative Cloud services',
            'backup': 'Backup services running at boot'
        }

        found_issues = []
        for service in all_services:
            service_lower = service.lower()
            for pattern, description in suspicious_patterns.items():
                if pattern in service_lower:
                    found_issues.append({'service': service, 'reason': description})

        if found_issues:
            print(f"   ⚠️ Found {len(found_issues)} potentially problematic service(s)")
            self.anomalies.append({
                'type': 'suspicious_services',
                'severity': 'warning',
                'message': f'Found {len(found_issues)} services known to slow boot',
                'services': found_issues
            })
            service_types = {}
            for issue in found_issues:
                key = issue['reason']
                service_types.setdefault(key, []).append(issue['service'])
            for reason, services in service_types.items():
                self.suggestions.append({
                    'priority': 'medium',
                    'category': 'optimization',
                    'title': f'Disable: {reason}',
                    'description': f'Found {len(services)} service(s) of this type',
                    'services': services[:3],
                    'actions': [
                        'Consider if these services are needed',
                        'Disable auto-updates manually',
                        'Remove unused apps'
                    ]
                })
            for issue in found_issues[:5]:
                print(f"      - {issue['service']} ({issue['reason']})")
        else:
            print("   ✅ No obviously problematic services detected")

    def analyze_boot_trends(self):
        print("\n🔍 Analyzing boot trends...")
        if len(self.boot_records) < 2:
            print("   ℹ️ Need at least 2 boot records to detect trends")
            return

        service_counts = [r.get('launch_daemons_count',0) + r.get('launch_agents_count',0)
                          for r in self.boot_records]

        increase = service_counts[-1] - service_counts[0]
        if increase > 50:
            print(f"   📈 Services increased by {increase} since first boot!")
            self.anomalies.append({
                'type': 'degrading_performance',
                'severity': 'warning',
                'message': f'Service count increased by {increase}',
                'impact': 'Boot likely slower over time'
            })
            self.suggestions.append({
                'priority': 'high',
                'category': 'maintenance',
                'title': 'System Cleanup Recommended',
                'description': 'Your Mac is accumulating services',
                'actions': [
                    'Uninstall unused apps',
                    'Clear old launch agents',
                    'Consider fresh macOS install if very bloated'
                ]
            })
        else:
            print(f"   ✅ Service count stable (change: {increase})")

        # Plot trends
        self.plot_service_trends(service_counts)

    def plot_service_trends(self, counts):
        plt.figure(figsize=(8,4))
        plt.plot(range(1, len(counts)+1), counts, marker='o', color='blue')
        plt.title('Boot Service Count Over Time')
        plt.xlabel('Boot Session')
        plt.ylabel('Total Services')
        plt.grid(True)
        plt.tight_layout()
        os.makedirs('plots', exist_ok=True)
        plot_file = f'plots/service_trends_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
        plt.savefig(plot_file)
        plt.close()
        print(f"   📊 Trend plot saved to: {plot_file}")

    def analyze_disk_health(self):
        print("\n🔍 Analyzing disk performance...")
        latest = self.boot_records[-1]
        disk_io = latest.get('disk_io', '')
        if not disk_io:
            print("   ⚠️ No disk I/O data available")
            return
        print("   ℹ️ Disk I/O data collected (detailed analysis coming soon)")
        self.suggestions.append({
            'priority': 'low',
            'category': 'performance',
            'title': 'Monitor Disk Health',
            'description': 'Keep an eye on disk performance',
            'actions': [
                'Check Disk Utility for errors',
                'Ensure at least 15% free space',
                'Consider SSD upgrade if needed'
            ]
        })

    def ml_anomaly_detection(self):
        print("\n🤖 ML Anomaly Detection (Z-score based)...")
        if len(self.boot_records) < 5:
            print("   ℹ️ Not enough boots for ML detection (need 5+)")
            return
        service_counts = [r.get('launch_daemons_count',0) + r.get('launch_agents_count',0)
                          for r in self.boot_records]
        mean = statistics.mean(service_counts)
        stdev = statistics.stdev(service_counts)
        latest = service_counts[-1]
        z = (latest - mean)/stdev if stdev != 0 else 0
        print(f"   Baseline average services: {mean:.1f}")
        print(f"   Latest boot services: {latest}")
        print(f"   Change from baseline: {latest - mean:+.1f}")
        if abs(z) > 2:
            self.anomalies.append({
                'type':'ml_detected_anomaly',
                'severity':'warning',
                'message': f'ML detected unusual boot (Z-score={z:.2f})'
            })

    def generate_report(self):
        print("\n" + "="*60)
        print("📋 BOOT ANALYSIS REPORT")
        print("="*60)
        latest = self.boot_records[-1]
        print(f"🖥️  macOS Version: {latest['system_info'].get('macos_version','Unknown')}")
        print(f"Hardware: {latest['system_info'].get('hardware_model','Unknown')}")
        print(f"Last Boot: {latest['boot_time']['datetime'] if latest.get('boot_time') else 'Unknown'}")
        print(f"Uptime: {latest['uptime']['formatted'] if latest.get('uptime') else 'Unknown'}")
        print("\n🚨 ANOMALIES DETECTED")
        if self.anomalies:
            for i,a in enumerate(self.anomalies,1):
                icon = {'critical':'🔴','warning':'🟡','info':'🔵'}.get(a['severity'],'⚪')
                print(f"\n   {icon} Anomaly #{i}: {a['type'].replace('_',' ').title()}")
                print(f"      {a['message']}")
                if 'impact' in a:
                    print(f"      Impact: {a['impact']}")
        else:
            print("   ✅ No major anomalies detected!")

        print("\n💡 OPTIMIZATION SUGGESTIONS")
        if self.suggestions:
            priority_order = {'high':0,'medium':1,'low':2}
            sorted_s = sorted(self.suggestions,key=lambda x: priority_order.get(x['priority'],3))
            for i,s in enumerate(sorted_s,1):
                icon = {'high':'🔴','medium':'🟡','low':'🟢'}.get(s['priority'],'⚪')
                print(f"\n   {icon} Suggestion #{i} [{s['priority'].upper()}]")
                print(f"      {s['title']}")
                print(f"      {s['description']}")
                print("      Actions:")
                for a in s['actions']:
                    print(f"         • {a}")
                if 'services' in s:
                    print("      Affected services:")
                    for svc in s['services']:
                        print(f"         - {svc}")
        else:
            print("   ✅ No optimization needed!")

        os.makedirs('reports', exist_ok=True)
        report_file = f'reports/analysis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        json.dump({
            'timestamp':datetime.now().isoformat(),
            'anomalies':self.anomalies,
            'suggestions':self.suggestions,
            'boot_records_analyzed':len(self.boot_records)
        }, open(report_file,'w'), indent=2)
        print(f"\n💾 Full report saved to: {report_file}")

    def run(self):
        print("🚀 Boot Anomaly Analyzer Starting...")
        print("="*60)
        if not self.load_data(): return
        self.analyze_service_count()
        self.analyze_suspicious_services()
        self.analyze_boot_trends()
        self.analyze_disk_health()
        self.ml_anomaly_detection()
        self.generate_report()
        print("\n✨ Analysis complete!")

def main():
    analyzer = BootAnalyzer()
    analyzer.run()

if __name__ == "__main__":
    main()
