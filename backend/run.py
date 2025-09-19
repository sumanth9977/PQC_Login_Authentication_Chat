#!/usr/bin/env python3
"""
ML-KEM Multi-Service Runner
Unified runner for all ML-KEM services with process management

Services:
- kem-demo: 3x3 KEM Demo (port 5000)
- signin: ML-KEM Authentication (port 5001)  
- chat: Secure Chat Server (port 5002)

Usage Examples:
  python run.py kem-demo              # Start KEM demo only
  python run.py signin                # Start signin server only
  python run.py chat                  # Start chat server only
  python run.py all                   # Start all services
  python run.py all --env production  # Start all in production mode
  python run.py --health-check        # Check service health
  python run.py --stop-all            # Stop all running services
"""

import os
import sys
import time
import signal
import argparse
import subprocess
import threading
import requests
from datetime import datetime
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import get_config, ServiceConfig, get_service_config

class Colors:
    """ANSI color codes for pretty output"""
    BLUE = '\033[94m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

class ServiceManager:
    """Manages multiple ML-KEM services"""
    
    def __init__(self, environment='development'):
        self.environment = environment
        self.config = get_config(environment)
        self.processes = {}
        self.running = True
        
        # Service definitions with their Python files
        self.services = {
            'kem-demo': {
                'name': '3x3 KEM Demo',
                'file': 'three_by_three_kem.py',
                'port': 5000,
                'icon': '',
                'health_endpoint': '/'
            },
            'signin': {
                'name': 'ML-KEM Authentication',
                'file': 'ml-kem-signin.py', 
                'port': 5001,
                'icon': '',
                'health_endpoint': '/'
            },
            'chat': {
                'name': 'Secure Chat Server',
                'file': 'chat.py',
                'port': 5002,
                'icon': '',
                'health_endpoint': '/'
            }
        }
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        """Handle shutdown signals"""
        print(f"\n{Colors.YELLOW} Received shutdown signal...{Colors.END}")
        self.shutdown_all()
        sys.exit(0)
    
    def print_banner(self):
        """Print startup banner"""
        print(f"{Colors.BOLD}{Colors.BLUE}=" * 70)
        print(f" ML-KEM MULTI-SERVICE PLATFORM")
        print(f"=" * 70)
        print(f" Environment: {Colors.CYAN}{self.environment.upper()}{Colors.BLUE}")
        print(f"  Configuration: {self.config.__name__}")
        print(f" Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"=" * 70 + Colors.END)
    
    def check_dependencies(self):
        """Check if required dependencies are installed"""
        required_packages = [
            ('flask', 'Flask'),
            ('flask_cors', 'Flask-CORS'),
            ('Crypto', 'pycryptodome'),
            ('jwt', 'PyJWT')
        ]
        
        optional_packages = [
            ('oqs', 'liboqs-python')
        ]
        
        missing = []
        for package, name in required_packages:
            try:
                __import__(package)
            except ImportError:
                missing.append(name)
        
        if missing:
            print(f"{Colors.RED} Missing dependencies: {', '.join(missing)}{Colors.END}")
            print(f"{Colors.YELLOW}Install with: pip install {' '.join(missing)}{Colors.END}")
            return False
        
        # Check optional dependencies
        for package, name in optional_packages:
            try:
                __import__(package)
                print(f"{Colors.GREEN} Optional: {name} is available{Colors.END}")
            except ImportError:
                print(f"{Colors.YELLOW}  Optional: {name} not available (will use mock implementation){Colors.END}")
        
        return True
    
    def check_file_exists(self, service_key):
        """Check if service file exists"""
        service = self.services[service_key]
        file_path = Path(service['file'])
        
        if not file_path.exists():
            print(f"{Colors.RED} Service file not found: {service['file']}{Colors.END}")
            return False
        
        return True
    
    def start_service(self, service_key, background=True):
        """Start a single service"""
        if service_key not in self.services:
            print(f"{Colors.RED} Unknown service: {service_key}{Colors.END}")
            return False
        
        service = self.services[service_key]
        
        # Check if file exists
        if not self.check_file_exists(service_key):
            return False
        
        # Check if port is already in use
        if self.is_port_in_use(service['port']):
            print(f"{Colors.YELLOW}  Port {service['port']} already in use for {service['name']}{Colors.END}")
            return False
        
        print(f"{Colors.GREEN}{service['icon']} Starting {Colors.BOLD}{service['name']}{Colors.END}{Colors.GREEN} on port {service['port']}...{Colors.END}")
        
        # Set environment variables
        env = os.environ.copy()
        env['FLASK_ENV'] = self.environment
        env['PYTHONPATH'] = os.getcwd()
        
        try:
            if background:
                # Start as background process
                process = subprocess.Popen(
                    [sys.executable, service['file']],
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    cwd=os.getcwd()
                )
                self.processes[service_key] = process
                
                # Wait a moment and check if process started successfully
                time.sleep(2)
                if process.poll() is None:
                    print(f"{Colors.GREEN} {service['name']} started successfully (PID: {process.pid}){Colors.END}")
                    return True
                else:
                    stdout, stderr = process.communicate()
                    print(f"{Colors.RED} {service['name']} failed to start{Colors.END}")
                    if stderr:
                        print(f"{Colors.RED}Error: {stderr.decode()}{Colors.END}")
                    return False
            else:
                # Start in foreground (for single service)
                subprocess.run([sys.executable, service['file']], env=env, cwd=os.getcwd())
                return True
                
        except Exception as e:
            print(f"{Colors.RED} Failed to start {service['name']}: {e}{Colors.END}")
            return False
    
    def stop_service(self, service_key):
        """Stop a single service"""
        if service_key in self.processes:
            process = self.processes[service_key]
            service = self.services[service_key]
            
            print(f"{Colors.YELLOW} Stopping {service['name']}...{Colors.END}")
            
            try:
                process.terminate()
                process.wait(timeout=10)
                print(f"{Colors.GREEN} {service['name']} stopped successfully{Colors.END}")
            except subprocess.TimeoutExpired:
                print(f"{Colors.RED}  Force killing {service['name']}...{Colors.END}")
                process.kill()
                process.wait()
            
            del self.processes[service_key]
    
    def start_all_services(self):
        """Start all services in background"""
        print(f"{Colors.CYAN} Starting all ML-KEM services...{Colors.END}\n")
        
        success_count = 0
        for service_key in self.services:
            if self.start_service(service_key, background=True):
                success_count += 1
            time.sleep(1)  # Stagger startup
        
        print(f"\n{Colors.CYAN} Service Startup Summary:{Colors.END}")
        print(f" Successfully started: {success_count}/{len(self.services)} services")
        
        if success_count > 0:
            self.print_service_urls()
            self.monitor_services()
        
        return success_count > 0
    
    def shutdown_all(self):
        """Shutdown all running services"""
        if not self.processes:
            print(f"{Colors.YELLOW}No running services to stop{Colors.END}")
            return
        
        print(f"{Colors.YELLOW} Shutting down all services...{Colors.END}")
        
        for service_key in list(self.processes.keys()):
            self.stop_service(service_key)
        
        print(f"{Colors.GREEN} All services stopped{Colors.END}")
    
    def is_port_in_use(self, port):
        """Check if a port is already in use"""
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(('localhost', port)) == 0
    
    def check_service_health(self, service_key):
        """Check if service is healthy"""
        service = self.services[service_key]
        url = f"http://localhost:{service['port']}{service['health_endpoint']}"
        
        try:
            response = requests.get(url, timeout=5)
            return response.status_code == 200
        except requests.RequestException:
            return False
    
    def print_service_urls(self):
        """Print service URLs"""
        print(f"\n{Colors.BOLD}{Colors.CYAN} Service URLs:{Colors.END}")
        print(f"{Colors.CYAN}{'='*50}{Colors.END}")
        
        for service_key, service in self.services.items():
            status = " RUNNING" if service_key in self.processes else " STOPPED"
            url = f"http://localhost:{service['port']}"
            print(f"{service['icon']} {Colors.WHITE}{service['name']:<25}{Colors.END} {status}")
            print(f"   {Colors.BLUE}{url}{Colors.END}")
        
        print(f"{Colors.CYAN}{'='*50}{Colors.END}")
        
        # Production URLs
        if self.environment == 'production':
            print(f"\n{Colors.BOLD}{Colors.PURPLE}🌍 Production URLs (EC2):{Colors.END}")
            ec2_ip = ServiceConfig.EC2_PUBLIC_IP
            for service_key, service in self.services.items():
                url = f"http://{ec2_ip}:{service['port']}"
                print(f"{service['icon']} {Colors.PURPLE}{url}{Colors.END}")
    
    def monitor_services(self):
        """Monitor running services"""
        print(f"\n{Colors.GREEN} Monitoring services... (Press Ctrl+C to stop all){Colors.END}")
        print(f"{Colors.YELLOW}Health checks every 30 seconds{Colors.END}\n")
        
        try:
            while self.running and self.processes:
                time.sleep(30)
                
                print(f"{Colors.CYAN} Health Check - {datetime.now().strftime('%H:%M:%S')}{Colors.END}")
                
                for service_key in list(self.processes.keys()):
                    process = self.processes[service_key]
                    service = self.services[service_key]
                    
                    # Check if process is still running
                    if process.poll() is not None:
                        print(f"{Colors.RED} {service['name']} process died (exit code: {process.returncode}){Colors.END}")
                        del self.processes[service_key]
                        continue
                    
                    # Check HTTP health
                    if self.check_service_health(service_key):
                        print(f"{Colors.GREEN} {service['name']} - Healthy{Colors.END}")
                    else:
                        print(f"{Colors.YELLOW}  {service['name']} - HTTP check failed{Colors.END}")
                
                if not self.processes:
                    print(f"{Colors.RED} All services have stopped{Colors.END}")
                    break
                    
                print()  # Empty line for readability
                
        except KeyboardInterrupt:
            pass  # Handled by signal handler
    
    def health_check_all(self):
        """Perform health check on all services"""
        print(f"{Colors.CYAN}🔍 Checking health of all services...{Colors.END}\n")
        
        for service_key, service in self.services.items():
            print(f"{service['icon']} {Colors.WHITE}{service['name']:<25}{Colors.END}", end=" ")
            
            if self.is_port_in_use(service['port']):
                if self.check_service_health(service_key):
                    print(f"{Colors.GREEN} HEALTHY{Colors.END}")
                else:
                    print(f"{Colors.YELLOW} RUNNING (HTTP check failed){Colors.END}")
            else:
                print(f"{Colors.RED} NOT RUNNING{Colors.END}")

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='ML-KEM Multi-Service Runner',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py kem-demo              # Start KEM demo only
  python run.py signin                # Start signin server only  
  python run.py chat                  # Start chat server only
  python run.py all                   # Start all services
  python run.py all --env production  # Start all in production
  python run.py --health-check        # Check service health
  python run.py --stop-all            # Stop all services
        """
    )
    
    parser.add_argument(
        'service',
        nargs='?',
        choices=['kem-demo', 'signin', 'chat', 'all'],
        help='Service to start (default: all)',
        default='all'
    )
    
    parser.add_argument(
        '--env',
        choices=['development', 'production', 'testing'],
        default='development',
        help='Environment to run in (default: development)'
    )
    
    parser.add_argument(
        '--health-check',
        action='store_true',
        help='Check health of all services'
    )
    
    parser.add_argument(
        '--stop-all',
        action='store_true',
        help='Stop all running services'
    )
    
    parser.add_argument(
        '--list-services',
        action='store_true',
        help='List all available services'
    )
    
    args = parser.parse_args()
    
    # Create service manager
    manager = ServiceManager(args.env)
    
    # Handle special commands
    if args.health_check:
        manager.health_check_all()
        return
    
    if args.stop_all:
        manager.shutdown_all()
        return
    
    if args.list_services:
        print(f"{Colors.CYAN} Available Services:{Colors.END}")
        for key, service in manager.services.items():
            print(f"{service['icon']} {Colors.WHITE}{key:<12}{Colors.END} - {service['name']} (port {service['port']})")
        return
    
    # Check dependencies
    if not manager.check_dependencies():
        sys.exit(1)
    
    # Print banner
    manager.print_banner()
    
    try:
        if args.service == 'all':
            # Start all services
            success = manager.start_all_services()
            if not success:
                print(f"{Colors.RED} Failed to start services{Colors.END}")
                sys.exit(1)
        else:
            # Start single service in foreground
            print(f"{Colors.GREEN}🚀 Starting {args.service} in foreground mode...{Colors.END}")
            if not manager.start_service(args.service, background=False):
                sys.exit(1)
    
    except KeyboardInterrupt:
        pass  # Handled by signal handler
    except Exception as e:
        print(f"{Colors.RED} Unexpected error: {e}{Colors.END}")
        manager.shutdown_all()
        sys.exit(1)

if __name__ == '__main__':
    main()