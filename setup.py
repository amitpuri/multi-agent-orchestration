"""
setup.py
--------
Setup script for Multi-Agent Orchestration System.
Helps users get started quickly by creating necessary directories and configuration.
"""

import os
import sys
from pathlib import Path


def create_directories():
    """Create necessary directories for the project."""
    directories = [
        "data/logs",
        "data/performance",
    ]
    
    for directory in directories:
        path = Path(directory)
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            print(f"[OK] Created directory: {directory}")
        else:
            print(f"[OK] Directory already exists: {directory}")


def check_env_file():
    """Check if .env file exists and contains necessary variables."""
    env_path = Path(".env")
    
    if not env_path.exists():
        print("[!] .env file not found. Creating template...")
        create_env_template()
    else:
        print("[OK] .env file found")
        check_env_variables(env_path)


def create_env_template():
    """Create a template .env file."""
    env_content = """# Anthropic API Key (required)
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Agent Gateway Configuration
GATEWAY_URL=http://localhost:3000
GATEWAY_ADMIN_URL=http://localhost:15000

# Agent Ports
RESEARCH_AGENT_PORT=9998
ANALYSIS_AGENT_PORT=9997
SYNTHESIS_AGENT_PORT=9996
VALIDATION_AGENT_PORT=9995

# Master Coordinator
COORDINATOR_MODE=consensus

# Performance Settings
MAX_CONCURRENT_TASKS=3
TASK_TIMEOUT=60
MAX_RETRIES=2

# Synthesis Settings
CONFIDENCE_THRESHOLD=0.7
DEFAULT_SYNTHESIS_TYPE=consensus

# Logging
LOG_LEVEL=INFO
ENABLE_PERFORMANCE_TRACKING=true
"""
    
    with open(".env", "w") as f:
        f.write(env_content)
    
    print("[OK] Created .env template. Please edit with your API keys.")


def check_env_variables(env_path):
    """Check if required environment variables are set."""
    required_vars = ["ANTHROPIC_API_KEY"]
    optional_vars = [
        "GATEWAY_URL",
        "COORDINATOR_MODE",
        "MAX_CONCURRENT_TASKS"
    ]
    
    with open(env_path, "r") as f:
        env_content = f.read()
    
    missing_required = []
    missing_optional = []
    
    for var in required_vars:
        if var not in env_content or "your_" in env_content.lower():
            missing_required.append(var)
    
    for var in optional_vars:
        if var not in env_content:
            missing_optional.append(var)
    
    if missing_required:
        print(f"[!] Missing required environment variables: {', '.join(missing_required)}")
        print("  Please edit .env and add your API keys.")
    
    if missing_optional:
        print(f"[i] Missing optional environment variables: {', '.join(missing_optional)}")
        print("  These will use default values.")
    
    if not missing_required:
        print("[OK] All required environment variables configured")


def check_dependencies():
    """Check if required dependencies are installed."""
    required_packages = [
        "fastapi",
        "uvicorn",
        "anthropic",
        "httpx",
        "pydantic",
        "python-dotenv",
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == "python-dotenv":
                __import__("dotenv")
            else:
                __import__(package.replace("-", "_"))
            print(f"[OK] {package} is installed")
        except ImportError:
            missing_packages.append(package)
            print(f"[X] {package} is not installed")
    
    if missing_packages:
        print(f"\n[!] Missing packages: {', '.join(missing_packages)}")
        print("Install them with: pip install -r requirements.txt")
        return False
    
    return True


def check_agent_gateway():
    """Check if Agent Gateway is installed."""
    try:
        import subprocess
        result = subprocess.run(
            ["agentgateway", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print(f"[OK] Agent Gateway is installed (version: {result.stdout.strip()})")
            return True
        else:
            print("[X] Agent Gateway is not installed")
            print("Install it from: https://agentgateway.dev")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("[X] Agent Gateway is not installed")
        print("Install it from: https://agentgateway.dev")
        return False


def check_ports():
    """Check if required ports are available."""
    import socket
    
    ports = {
        3000: "Agent Gateway",
        9998: "Research Agent",
        9997: "Analysis Agent",
        9996: "Synthesis Agent",
        9995: "Validation Agent",
    }
    
    available_ports = []
    occupied_ports = []
    
    for port, service in ports.items():
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('localhost', port))
        sock.close()
        
        if result != 0:
            available_ports.append(port)
            print(f"[OK] Port {port} ({service}) is available")
        else:
            occupied_ports.append(port)
            print(f"[!] Port {port} ({service}) is already in use")
    
    return len(occupied_ports) == 0


def create_startup_script():
    """Create a startup script for convenience."""
    script_content = """#!/bin/bash
# Startup script for Multi-Agent Orchestration System

echo "Starting Multi-Agent Orchestration System..."
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Error: .env file not found. Please run setup.py first."
    exit 1
fi

# Load environment variables
export $(cat .env | grep -v '^#' | xargs)

echo "Step 1: Starting specialized agents..."
cd agents

# Start agents in background
echo "Starting Research Agent on port $RESEARCH_AGENT_PORT..."
uvicorn research_agent:app --port $RESEARCH_AGENT_PORT --reload > ../data/logs/research_agent.log 2>&1 &
RESEARCH_PID=$!

echo "Starting Analysis Agent on port $ANALYSIS_AGENT_PORT..."
uvicorn analysis_agent:app --port $ANALYSIS_AGENT_PORT --reload > ../data/logs/analysis_agent.log 2>&1 &
ANALYSIS_PID=$!

echo "Starting Synthesis Agent on port $SYNTHESIS_AGENT_PORT..."
uvicorn synthesis_agent:app --port $SYNTHESIS_AGENT_PORT --reload > ../data/logs/synthesis_agent.log 2>&1 &
SYNTHESIS_PID=$!

echo "Starting Validation Agent on port $VALIDATION_AGENT_PORT..."
uvicorn validation_agent:app --port $VALIDATION_AGENT_PORT --reload > ../data/logs/validation_agent.log 2>&1 &
VALIDATION_PID=$!

cd ..

echo ""
echo "Step 2: Agents started. PIDs:"
echo "  Research Agent: $RESEARCH_PID"
echo "  Analysis Agent: $ANALYSIS_PID"
echo "  Synthesis Agent: $SYNTHESIS_PID"
echo "  Validation Agent: $VALIDATION_PID"
echo ""

echo "Step 3: Please start Agent Gateway manually:"
echo "  agentgateway -f config/config_minimal.yaml"
echo ""

echo "Step 4: After Gateway is running, start the Master Coordinator:"
echo "  cd agents && python master_coordinator.py"
echo ""

echo "To stop all agents, run: ./stop_agents.sh"
"""
    
    script_path = Path("start_agents.sh")
    with open(script_path, "w") as f:
        f.write(script_content)
    
    # Make executable on Unix systems
    try:
        os.chmod(script_path, 0o755)
        print("[OK] Created startup script: start_agents.sh")
    except:
        print("[OK] Created startup script: start_agents.sh (make executable manually)")


def create_stop_script():
    """Create a stop script for convenience."""
    script_content = """#!/bin/bash
# Stop script for Multi-Agent Orchestration System

echo "Stopping all agents..."
pkill -f "research_agent:app"
pkill -f "analysis_agent:app"
pkill -f "synthesis_agent:app"
pkill -f "validation_agent:app"

echo "All agents stopped."
"""
    
    script_path = Path("stop_agents.sh")
    with open(script_path, "w") as f:
        f.write(script_content)
    
    try:
        os.chmod(script_path, 0o755)
        print("[OK] Created stop script: stop_agents.sh")
    except:
        print("[OK] Created stop script: stop_agents.sh (make executable manually)")


def create_example_queries():
    """Create a file with example queries."""
    queries_content = """# Example Queries for Multi-Agent Orchestration System

## Complex Research Queries

1. "Analyze the current state of artificial intelligence, including recent breakthroughs, ethical considerations, and future implications"

2. "Compare different approaches to renewable energy adoption and provide recommendations for policy makers"

3. "Investigate the impact of remote work on urban development and economic patterns"

## Data Analysis Queries

4. "Analyze trends in global climate data and identify key patterns and anomalies"

5. "Compare the economic performance of different regions and identify factors contributing to success"

## Synthesis Queries

6. "Combine information from multiple sources about quantum computing applications"

7. "Integrate diverse perspectives on the future of transportation technology"

## Validation Queries

8. "Review the following analysis for accuracy and completeness: [insert analysis text]"

9. "Quality check this research output for potential issues: [insert research text]"

## Multi-Step Complex Queries

10. "Research the impact of AI on healthcare, analyze the economic implications, synthesize the findings, and validate the conclusions"

## Testing Individual Agents

### Research Agent
- "Explain quantum computing in simple terms"
- "Research the history of space exploration"

### Analysis Agent
- "Analyze the benefits and drawbacks of remote work"
- "Compare different programming paradigms"

### Synthesis Agent
- "Combine these two viewpoints on climate change: [viewpoint 1] [viewpoint 2]"
- "Synthesize a comprehensive overview of machine learning"

### Validation Agent
- "Review this analysis for logical consistency: [analysis text]"
- "Check this research for factual accuracy: [research text]"
"""
    
    with open("example_queries.txt", "w") as f:
        f.write(queries_content)
    
    print("[OK] Created example queries file: example_queries.txt")


def main():
    """Main setup function."""
    print("=" * 60)
    print("Multi-Agent Orchestration System - Setup")
    print("=" * 60)
    print()
    
    print("Step 1: Creating directories...")
    create_directories()
    print()
    
    print("Step 2: Checking environment configuration...")
    check_env_file()
    print()
    
    print("Step 3: Checking dependencies...")
    deps_installed = check_dependencies()
    print()
    
    print("Step 4: Checking Agent Gateway...")
    check_agent_gateway()
    print()
    
    print("Step 5: Checking port availability...")
    ports_available = check_ports()
    print()
    
    if deps_installed:
        print("Step 6: Creating convenience scripts...")
        create_startup_script()
        create_stop_script()
        print()
        
        print("Step 7: Creating example queries...")
        create_example_queries()
        print()
    
    print("=" * 60)
    print("Setup Summary")
    print("=" * 60)
    
    if deps_installed and ports_available:
        print("[OK] System is ready to run")
        print()
        print("Next steps:")
        print("1. Edit .env and add your ANTHROPIC_API_KEY")
        print("2. Start Agent Gateway: agentgateway -f config/config_minimal.yaml")
        print("3. Start agents: ./start_agents.sh (or manually)")
        print("4. Run coordinator: cd agents && python master_coordinator.py")
        print("5. Or test individual agents via curl commands")
    else:
        print("[!] Please resolve the issues above before running the system")
        if not deps_installed:
            print("   Install dependencies: pip install -r requirements.txt")
        if not ports_available:
            print("   Free up required ports or change port configuration")
    
    print()
    print("For detailed instructions, see README.md")
    print("For architecture details, see ARCHITECTURE.md")


if __name__ == "__main__":
    main()