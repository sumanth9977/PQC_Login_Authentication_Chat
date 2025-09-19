# 3x3 KEM Demo only
python run.py kem-demo

# Authentication server only  
python run.py signin

# Chat server only
python run.py chat

# Development mode (default)
python run.py all

# Production mode with EC2 URLs
python run.py all --env production

# Testing mode
python run.py all --env testing

# Check service health
python run.py --health-check

# Stop all running services
python run.py --stop-all

# List available services
python run.py --list-services
