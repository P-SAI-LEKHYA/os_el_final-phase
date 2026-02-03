#!/usr/bin/env python3
"""
Boot Anomaly Analyzer - Detects problems and gives suggestions!
This analyzes your boot data and finds issues.
"""
import statistics
import json
import os
import glob
from datetime import datetime

class BootAnalyzer:
    """
    Main analyzer class that detects anomalies and generates suggestions.
    """
    
    def __init__(self):
        self.data_files = []
        self.boot_records = []
        self.anomalies = []
        self.suggestions = []
        
    def load_data(self):
        """
        Load all boot data files from the data directory.
        """
        print("📂 Loading boot data files...")
        
        data_path = 'data/boot_data_*.json'
        self.data_files = glob.glob(data_path)
        
        if not self.data_files:
            print("❌ No data files found! Run collector.py first.")
            return False
        
        print(f"✅ Found {len(self.data_files)} boot record(s)")
        
        # Load each file
        for filepath in self.data_files:
            try:
                with open(filepath, 'r') as f:
                    data = json.load(f)
                    self.boot_records.append(data)
            except Exception as e:
                print(f"⚠️  Error loading {filepath}: {e}")
        
        return True
    
    def analyze_service_count(self):
        """
        ANOMALY CHECK #1: Too many services at startup
        Normal Macs have 200-300 services. More = slower boot.
        """
        print("\n🔍 Analyzing service counts...")
        
        latest = self.boot_records[-1]  # Most recent boot
        daemon_count = latest.get('launch_daemons_count', 0)
        agent_count = latest.get('launch_agents_count', 0)
        total_services = daemon_count + agent_count
        
        print(f"   System Services: {daemon_count}")
        print(f"   User Services: {agent_count}")
        print(f"   Total: {total_services}")
        
        if total_services > 600:
            severity = "🔴 CRITICAL"
            self.anomalies.append({
                'type': 'excessive_services',
                'severity': 'critical',
                'message': f'Extremely high service count: {total_services}',
                'impact': 'Major boot time delay (30-60+ seconds)'
            })
            self.suggestions.append({
                'priority': 'high',
                'category': 'services',
                'title': 'Remove Unnecessary Services',
                'description': f'You have {total_services} services - way above normal (200-300)',
                'actions': [
                    'Review and remove unused applications',
                    'Check for old Java, Adobe, or Microsoft updaters',
                    'Disable services you don\'t need in System Preferences'
                ]
            })
        elif total_services > 400:
            severity = "🟡 WARNING"
            self.anomalies.append({
                'type': 'high_services',
                'severity': 'warning',
                'message': f'High service count: {total_services}',
                'impact': 'Moderate boot time delay (10-30 seconds)'
            })
            self.suggestions.append({
                'priority': 'medium',
                'category': 'services',
                'title': 'Optimize Service Count',
                'description': f'You have {total_services} services (normal is 200-300)',
                'actions': [
                    'Review launch agents in ~/Library/LaunchAgents',
                    'Uninstall apps you no longer use',
                    'Check for duplicate or outdated updaters'
                ]
            })
        else:
            severity = "🟢 GOOD"
            print(f"   Status: {severity} - Service count is healthy")
            return
        
        print(f"   Status: {severity}")
    
    def analyze_suspicious_services(self):
        """
        ANOMALY CHECK #2: Detect known problematic services
        """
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
            print(f"   ⚠️  Found {len(found_issues)} potentially problematic service(s)")
            self.anomalies.append({
                'type': 'suspicious_services',
                'severity': 'warning',
                'message': f'Found {len(found_issues)} services known to slow boot',
                'services': found_issues
            })
            
            service_types = {}
            for issue in found_issues:
                key = issue['reason']
                if key not in service_types:
                    service_types[key] = []
                service_types[key].append(issue['service'])
            
            for reason, services in service_types.items():
                self.suggestions.append({
                    'priority': 'medium',
                    'category': 'optimization',
                    'title': f'Disable: {reason}',
                    'description': f'Found {len(services)} service(s) of this type',
                    'services': services[:3],
                    'actions': [
                        'Consider if you actually need these services',
                        'Disable auto-updates (check manually instead)',
                        'Remove apps you no longer use'
                    ]
                })
            
            for issue in found_issues[:5]:
                print(f"      - {issue['service']} (Reason: {issue['reason']})")
        else:
            print("   ✅ No obviously problematic services detected")
    
    def analyze_boot_trends(self):
        """
        ANOMALY CHECK #3: Compare boots over time with adaptive baseline.
        """
        print("\n🔍 Analyzing boot trends...")
        
        if len(self.boot_records) < 2:
            print("   ℹ️  Need at least 2 boot records to detect trends")
            return
        
        service_counts = [
            r.get('launch_daemons_count',0) + r.get('launch_agents_count',0)
            for r in self.boot_records
        ]
        
        baseline = statistics.mean(service_counts[:-1])
        latest = service_counts[-1]
        delta = latest - baseline
        
        print(f"   Baseline average services: {baseline:.1f}")
        print(f"   Latest boot services: {latest}")
        print(f"   Change from baseline: {delta:+.1f}")
        
        if delta > 30:
            print("   📈 Noticeable increase from normal behavior")
            self.anomalies.append({
                'type': 'degrading_performance',
                'severity': 'warning',
                'message': f'Services increased by {delta:.1f} over baseline',
                'impact': 'Boot performance may degrade'
            })
            self.suggestions.append({
                'priority': 'medium',
                'category': 'maintenance',
                'title': 'Service Growth Detected',
                'description': 'System deviates from learned baseline',
                'actions': [
                    'Review recently installed software',
                    'Check new launch agents or daemons',
                    'Monitor next few boots'
                ]
            })
        else:
            print("   ✅ Boot behavior stable relative to baseline")
    
    def ml_anomaly_detection(self):
        """
        Simple ML-based anomaly detection using Z-score.
        """
        print("\n🤖 ML Anomaly Detection (Z-score based)...")

        if len(self.boot_records) < 5:
            print("   ℹ️  Not enough data for ML (need at least 5 boots)")
            return

        service_counts = [
            record.get('launch_daemons_count', 0) +
            record.get('launch_agents_count', 0)
            for record in self.boot_records
        ]

        mean = statistics.mean(service_counts)
        stdev = statistics.stdev(service_counts)

        latest_count = service_counts[-1]

        if stdev == 0:
            print("   ℹ️  No variation detected yet")
            return

        z_score = (latest_count - mean) / stdev

        print(f"   Mean services: {mean:.2f}")
        print(f"   Std deviation: {stdev:.2f}")
        print(f"   Current Z-score: {z_score:.2f}")

        if abs(z_score) > 2:
            self.anomalies.append({
                'type': 'ml_detected_anomaly',
                'severity': 'warning',
                'message': f'ML detected abnormal boot (Z-score = {z_score:.2f})',
                'impact': 'Boot behavior deviates from learned baseline'
            })

            self.suggestions.append({
                'priority': 'high',
                'category': 'ml_analysis',
                'title': 'ML-detected Boot Anomaly',
                'description': 'Machine learning detected unusual boot behavior',
                'actions': [
                    'Check recently installed applications',
                    'Review new launch agents or daemons',
                    'Monitor next few boots for consistency'
                ]
            })
        else:
            print("   ✅ ML analysis: Boot is within normal range")
    
    def analyze_disk_health(self):
        """
        ANOMALY CHECK #4: Check disk I/O patterns
        """
        print("\n🔍 Analyzing disk performance...")
        
        latest = self.boot_records[-1]
        disk_io = latest.get('disk_io', '')
        
        if not disk_io:
            print("   ⚠️  No disk I/O data available")
            return
        
        print("   ℹ️  Disk I/O data collected (detailed analysis coming soon)")
        self.suggestions.append({
            'priority': 'low',
            'category': 'performance',
            'title': 'Monitor Disk Health',
            'description': 'Keep an eye on disk performance',
            'actions': [
                'Check Disk Utility for errors',
                'Ensure you have at least 15% free space',
                'Consider upgrading to larger/faster SSD if needed'
            ]
        })
    
    def generate_report(self):
        """
        Generate a comprehensive report with all findings.
        """
        print("\n" + "=" * 60)
        print("📋 BOOT ANALYSIS REPORT")
        print("=" * 60)
        
        latest = self.boot_records[-1]
        print("\n🖥️  SYSTEM OVERVIEW")
        print(f"   macOS Version: {latest['system_info'].get('macos_version', 'Unknown')}")
        print(f"   Hardware: {latest['system_info'].get('hardware_model', 'Unknown')}")
        print(f"   Last Boot: {latest['boot_time']['datetime'] if latest.get('boot_time') else 'Unknown'}")
        print(f"   Uptime: {latest['uptime']['formatted'] if latest.get('uptime') else 'Unknown'}")
        
        print("\n🚨 ANOMALIES DETECTED")
        if self.anomalies:
            for i, anomaly in enumerate(self.anomalies, 1):
                severity_icon = {
                    'critical': '🔴',
                    'warning': '🟡',
                    'info': '🔵'
                }.get(anomaly['severity'], '⚪')
                
                print(f"\n   {severity_icon} Anomaly #{i}: {anomaly['type'].replace('_', ' ').title()}")
                print(f"      {anomaly['message']}")
                if 'impact' in anomaly:
                    print(f"      Impact: {anomaly['impact']}")
        else:
            print("   ✅ No major anomalies detected - your boot looks healthy!")
        
        print("\n💡 OPTIMIZATION SUGGESTIONS")
        if self.suggestions:
            priority_order = {'high': 0, 'medium': 1, 'low': 2}
            sorted_suggestions = sorted(self.suggestions, key=lambda x: priority_order.get(x['priority'], 3))
            
            for i, suggestion in enumerate(sorted_suggestions, 1):
                priority_icon = {
                    'high': '🔴',
                    'medium': '🟡',
                    'low': '🟢'
                }.get(suggestion['priority'], '⚪')
                
                print(f"\n   {priority_icon} Suggestion #{i} [{suggestion['priority'].upper()}]")
                print(f"      {suggestion['title']}")
                print(f"      {suggestion['description']}")
                print(f"      Actions:")
                for action in suggestion['actions']:
                    print(f"         • {action}")
                
                if 'services' in suggestion:
                    print(f"      Affected services:")
                    for service in suggestion['services']:
                        print(f"         - {service}")
        else:
            print("   ✅ No optimization needed - you're all set!")
        
        print("\n" + "=" * 60)
        print("📊 SUMMARY")
        print(f"   Total Anomalies: {len(self.anomalies)}")
        print(f"   High Priority Fixes: {sum(1 for s in self.suggestions if s['priority'] == 'high')}")
        print(f"   Medium Priority: {sum(1 for s in self.suggestions if s['priority'] == 'medium')}")
        print(f"   Low Priority: {sum(1 for s in self.suggestions if s['priority'] == 'low')}")
        print("=" * 60)
        
        self.save_report()
    
    def save_report(self):
        os.makedirs('reports', exist_ok=True)
        filename = f"reports/analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'anomalies': self.anomalies,
            'suggestions': self.suggestions,
            'boot_records_analyzed': len(self.boot_records)
        }
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n💾 Full report saved to: {filename}")
    
    def run(self):
        print("🚀 Boot Anomaly Analyzer Starting...")
        print("=" * 60)
        
        if not self.load_data():
            return
        
        self.analyze_service_count()
        self.analyze_suspicious_services()
        self.analyze_boot_trends()
        self.analyze_disk_health()
        self.ml_anomaly_detection()
        self.generate_report()
        
        print("\n✨ Analysis complete!")
        print("💡 Next: Follow the suggestions above to optimize your boot!")

def main():
    analyzer = BootAnalyzer()
    analyzer.run()

if __name__ == "__main__":
    main()
