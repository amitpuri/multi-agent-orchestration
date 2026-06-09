# Multi-Agent Orchestration System

A sophisticated multi-agent orchestration platform with specialized agents, intelligent task distribution, and advanced result synthesis capabilities for complex problem-solving.

## Overview

This system implements state-of-the-art multi-agent coordination patterns including:

- **Hierarchical Supervision**: Master coordinator with intelligent worker registry
- **Intelligent Task Distribution**: Load balancing, priority queuing, and capability matching
- **Result Synthesis**: Multiple synthesis strategies (consensus, weighted, voting, hierarchical)
- **Quality Control**: Reflection/critic patterns and validation agents
- **A2A Protocol**: Full Agent-to-Agent protocol compliance via Agent Gateway

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Master Coordinator                           │
│  (Task Decomposition • Distribution • Synthesis)                │
└──────────────┬──────────────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Agent Gateway                                 │
│  (Authentication • Routing • Monitoring • Logging)             │
└──────┬──────────────┬──────────────┬──────────────┬─────────────┘
       │              │              │              │
       ▼              ▼              ▼              ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│  Research   │ │  Analysis   │ │  Synthesis  │ │ Validation  │
│   Agent     │ │   Agent     │ │   Agent     │ │   Agent     │
│  :9998      │ │  :9997      │ │  :9996      │ │  :9995      │
└─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘
```

## Specialized Agents

### 1. Research Agent (Port 9998)
- **Skills**: Research, search, investigation
- **Pattern**: Reflection/Critic for quality control
- **Purpose**: Information gathering and comprehensive research

### 2. Analysis Agent (Port 9997)
- **Skills**: Data analysis, logical reasoning, systematic evaluation
- **Pattern**: Framework-based analysis with validation
- **Purpose**: Structured analysis and logical deduction

### 3. Synthesis Agent (Port 9996)
- **Skills**: Information synthesis, knowledge integration, comprehensive summary
- **Pattern**: Coherence evaluation and refinement
- **Purpose**: Combining diverse information into coherent outputs

### 4. Validation Agent (Port 9995)
- **Skills**: Quality validation, quality assurance, content review
- **Pattern**: Comprehensive validation frameworks
- **Purpose**: Ensuring accuracy, consistency, and completeness

## Key Features

### Intelligent Task Distribution
- **Load Balancing**: Distributes tasks based on agent capacity and performance
- **Priority Queuing**: Critical tasks get higher priority
- **Capability Matching**: Routes tasks to agents with relevant skills
- **Performance Tracking**: Monitors response times and success rates

### Advanced Result Synthesis
- **Consensus Building**: Identifies common themes and resolves conflicts
- **Weighted Synthesis**: Prioritizes based on agent performance
- **Voting-based**: Majority opinion approaches
- **Hierarchical**: Expert-based prioritization

### Quality Control
- **Reflection Pattern**: Self-critique and revision for research outputs
- **Validation Frameworks**: Type-specific validation for different content
- **Coherence Evaluation**: Ensures logical flow and completeness
- **Error Recovery**: Automatic retry with failover handling

## Prerequisites

- Python 3.11+
- Agent Gateway (install from https://agentgateway.dev)
- Anthropic API key
- Dependencies: `pip install -r requirements.txt`

## Installation

1. **Clone the repository**
   ```bash
   cd multi-agent-orchestration
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```bash
   export ANTHROPIC_API_KEY=sk-ant-...
   ```

4. **Start Agent Gateway**
   ```bash
   agentgateway -f config/config_minimal.yaml
   ```

## Running the System

### Start Individual Agents

In separate terminals, start each specialized agent:

```bash
# Terminal 1: Research Agent
cd agents
uvicorn research_agent:app --port 9998 --reload

# Terminal 2: Analysis Agent
uvicorn analysis_agent:app --port 9997 --reload

# Terminal 3: Synthesis Agent
uvicorn synthesis_agent:app --port 9996 --reload

# Terminal 4: Validation Agent
uvicorn validation_agent:app --port 9995 --reload
```

### Run Master Coordinator

```bash
# Terminal 5: Master Coordinator
cd agents
python master_coordinator.py
```

## Usage Examples

### Direct Agent Communication

Test individual agents via Agent Gateway:

```bash
# Test Research Agent
curl -X POST http://localhost:3000/research/tasks/send \
  -H "Content-Type: application/json" \
  -d '{
    "id": "test-001",
    "message": {
      "role": "user",
      "parts": [{"kind": "text", "text": "Explain quantum computing in simple terms"}]
    }
  }'
```

### Multi-Agent Orchestration

Use the master coordinator for complex queries:

```python
from agents.master_coordinator import MasterCoordinator

coordinator = MasterCoordinator()
result = await coordinator.process_complex_query(
    "Analyze the impact of AI on healthcare, including ethical considerations and future trends",
    synthesis_type="consensus"
)
print(result)
```

## Synthesis Strategies

Choose the appropriate synthesis strategy based on your needs:

1. **Consensus** (default): Builds consensus by identifying common themes
2. **Weighted**: Prioritizes based on agent performance metrics
3. **Voting**: Uses majority opinion for decision making
4. **Hierarchical**: Expert-based prioritization (research > analysis > synthesis > validation)

## Agent Discovery

The system automatically discovers agents via their agent cards:

```bash
curl http://localhost:3000/research/.well-known/agent.json
curl http://localhost:3000/analysis/.well-known/agent.json
curl http://localhost:3000/synthesis/.well-known/agent.json
curl http://localhost:3000/validation/.well-known/agent.json
```

## Configuration

Edit `config/config_minimal.yaml` to customize:

- Agent ports and routes
- LLM provider settings
- Authentication policies
- Rate limiting
- Monitoring and logging

## Architecture Patterns

This system implements patterns from the [Agent Patterns Catalog](https://agentpatternscatalog.org):

1. **Supervisor-Worker**: Dynamic worker registry with capability matching
2. **Plan-and-Execute**: Complex query decomposition and parallel execution
3. **ReAct (Reason+Act)**: Thought → Action → Observation loops
4. **Reflection/Critic**: Quality control through self-critique and revision

## Monitoring

Access the Agent Gateway Admin UI at `http://localhost:15000/ui/` for:
- Live route monitoring
- Request traces
- Agent status
- Performance metrics

## Troubleshooting

### Agent Discovery Issues
- Ensure Agent Gateway is running
- Check agent ports are not in use
- Verify agent cards are accessible

### Task Distribution Problems
- Check agent load levels
- Verify skill matching in registry
- Review performance metrics

### Synthesis Quality Issues
- Try different synthesis strategies
- Check agent output quality
- Review confidence scores

## Contributing

Contributions are welcome! Please maintain the following patterns:
- A2A protocol compliance
- Reflection/critic patterns for quality control
- Comprehensive error handling
- Detailed logging and monitoring

## License

This project is part of the multi-agent orchestration research initiative.

## References

Based on patterns from:
- [Research Agent with Gateway Basics](https://github.com/agentgateway/research-agent-with-gateway-basics)
- [RAG Pipeline Vector Database](https://github.com/agentgateway/rag-pipeline-vector-db)
- [Agent Patterns Catalog](https://agentpatternscatalog.org)
- [Agent Gateway Documentation](https://agentgateway.dev)