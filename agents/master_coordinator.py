"""
master_coordinator.py
--------------------
Master coordinator for multi-agent orchestration system.
Implements advanced orchestration patterns including hierarchical supervision,
parallel execution, conflict resolution, and consensus building.
"""

from __future__ import annotations

import asyncio
import json
import os
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime
from enum import Enum

import anthropic
import httpx


# ── Constants ─────────────────────────────────────────────────────────────────

GATEWAY_BASE = "http://localhost:3000"
GATEWAY_ADMIN = "http://localhost:15000"

claude = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))
MODEL = "claude-sonnet-4-20250514"


# ══════════════════════════════════════════════════════════════════════════════
# Data Models for Multi-Agent Orchestration
# ══════════════════════════════════════════════════════════════════════════════

class TaskPriority(Enum):
    """Priority levels for task distribution."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class TaskStatus(Enum):
    """Status tracking for task execution."""
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CONFLICT = "conflict"


@dataclass
class AgentCapability:
    """Represents an agent's capabilities."""
    agent_id: str
    name: str
    skills: List[str]
    max_concurrent_tasks: int = 3
    current_load: int = 0
    avg_response_time: float = 0.0
    success_rate: float = 1.0


@dataclass
class DistributedTask:
    """A task to be distributed among agents."""
    task_id: str
    description: str
    required_skills: List[str]
    priority: TaskPriority = TaskPriority.MEDIUM
    estimated_complexity: float = 1.0
    status: TaskStatus = TaskStatus.PENDING
    assigned_agent: Optional[str] = None
    result: Optional[Any] = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 2


@dataclass
class SynthesisRequest:
    """Request for synthesizing multiple agent results."""
    synthesis_id: str
    original_query: str
    agent_results: Dict[str, Any]
    synthesis_type: str = "consensus"  # consensus, voting, weighted, hierarchical
    confidence_threshold: float = 0.7


@dataclass
class SynthesisResult:
    """Result of synthesizing multiple agent outputs."""
    synthesis_id: str
    final_answer: str
    confidence_score: float
    agent_contributions: Dict[str, float]
    conflict_resolution: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


# ══════════════════════════════════════════════════════════════════════════════
# Pattern 1: Enhanced Worker Registry with Load Balancing
# ══════════════════════════════════════════════════════════════════════════════

class EnhancedWorkerRegistry:
    """
    Enhanced worker registry with load balancing, capability matching,
    and performance tracking.
    """

    def __init__(self) -> None:
        self._agents: Dict[str, AgentCapability] = {}
        self._task_history: List[Dict] = []

    def register_agent(self, agent: AgentCapability) -> None:
        """Register an agent with its capabilities."""
        self._agents[agent.agent_id] = agent
        print(f"[registry] registered agent '{agent.name}' "
              f"| skills: {agent.skills} | capacity: {agent.max_concurrent_tasks}")

    def update_agent_load(self, agent_id: str, load_change: int) -> None:
        """Update agent's current load."""
        if agent_id in self._agents:
            self._agents[agent_id].current_load = max(0, 
                self._agents[agent_id].current_load + load_change)

    def update_agent_performance(self, agent_id: str, 
                                 response_time: float, success: bool) -> None:
        """Update agent's performance metrics."""
        if agent_id in self._agents:
            agent = self._agents[agent_id]
            # Exponential moving average for response time
            agent.avg_response_time = (
                0.7 * agent.avg_response_time + 0.3 * response_time
            )
            # Update success rate
            if success:
                agent.success_rate = min(1.0, agent.success_rate + 0.01)
            else:
                agent.success_rate = max(0.5, agent.success_rate - 0.05)

    def find_best_agent(self, required_skills: List[str], 
                       priority: TaskPriority) -> Optional[AgentCapability]:
        """
        Find the best agent for a task based on skills, load, and priority.
        Implements intelligent load balancing.
        """
        candidates = []
        
        for agent in self._agents.values():
            # Check skill match
            skill_match = any(skill.lower() in required_skills 
                            for skill in agent.skills)
            
            # Check availability (respect priority)
            max_load = agent.max_concurrent_tasks
            if priority == TaskPriority.CRITICAL:
                max_load = agent.max_concurrent_tasks + 1
            
            if skill_match and agent.current_load < max_load:
                # Calculate score (higher is better)
                load_score = 1.0 - (agent.current_load / max_load)
                performance_score = agent.success_rate * 0.7 + (
                    1.0 / (agent.avg_response_time + 1.0)
                ) * 0.3
                total_score = load_score * 0.6 + performance_score * 0.4
                
                candidates.append((agent, total_score))
        
        if not candidates:
            return None
        
        # Sort by score and return best
        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates[0][0]

    def get_agent_status(self) -> Dict[str, Any]:
        """Get status of all registered agents."""
        return {
            agent_id: {
                "name": agent.name,
                "skills": agent.skills,
                "load": f"{agent.current_load}/{agent.max_concurrent_tasks}",
                "avg_response_time": f"{agent.avg_response_time:.2f}s",
                "success_rate": f"{agent.success_rate:.1%}"
            }
            for agent_id, agent in self._agents.items()
        }


# ══════════════════════════════════════════════════════════════════════════════
# Pattern 2: Intelligent Task Distributor
# ══════════════════════════════════════════════════════════════════════════════

class TaskDistributor:
    """
    Intelligent task distribution with priority queuing, load balancing,
    and failover handling.
    """

    def __init__(self, registry: EnhancedWorkerRegistry) -> None:
        self.registry = registry
        self.task_queue: Dict[TaskPriority, List[ DistributedTask]] = {
            priority: [] for priority in TaskPriority
        }
        self.active_tasks: Dict[str, DistributedTask] = {}

    def enqueue_task(self, task: DistributedTask) -> None:
        """Add task to appropriate priority queue."""
        self.task_queue[task.priority].append(task)
        print(f"[distributor] enqueued task {task.task_id} "
              f"| priority: {task.priority.name}")

    async def distribute_tasks(self, http: httpx.AsyncClient) -> List[ str]:
        """
        Distribute queued tasks to available agents.
        Returns list of completed task IDs.
        """
        completed_tasks = []
        
        # Process tasks by priority (highest first)
        for priority in sorted(TaskPriority, key=lambda x: x.value, reverse=True):
            queue = self.task_queue[priority]
            
            while queue:
                task = queue[0]
                best_agent = self.registry.find_best_agent(
                    task.required_skills, task.priority
                )
                
                if best_agent:
                    # Assign task to agent
                    task.assigned_agent = best_agent.agent_id
                    task.status = TaskStatus.ASSIGNED
                    task.started_at = datetime.utcnow().isoformat()
                    
                    # Update agent load
                    self.registry.update_agent_load(best_agent.agent_id, 1)
                    
                    # Move from queue to active
                    self.active_tasks[task.task_id] = task
                    queue.pop(0)
                    
                    # Execute task
                    result = await self._execute_task(http, task, best_agent)
                    
                    # Update agent performance
                    execution_time = (
                        datetime.fromisoformat(task.completed_at) - 
                        datetime.fromisoformat(task.started_at)
                    ).total_seconds()
                    self.registry.update_agent_performance(
                        best_agent.agent_id, execution_time, result is not None
                    )
                    
                    # Update agent load
                    self.registry.update_agent_load(best_agent.agent_id, -1)
                    
                    if result:
                        task.result = result
                        task.status = TaskStatus.COMPLETED
                        completed_tasks.append(task.task_id)
                    else:
                        # Handle failure with retry
                        if task.retry_count < task.max_retries:
                            task.retry_count += 1
                            task.status = TaskStatus.PENDING
                            task.assigned_agent = None
                            self.task_queue[priority].append(task)
                        else:
                            task.status = TaskStatus.FAILED
                else:
                    # No available agent for this skill level
                    break
        
        return completed_tasks

    async def _execute_task(self, http: httpx.AsyncClient, 
                          task: DistributedTask, agent: AgentCapability) -> Optional[str]:
        """Execute a task on a specific agent."""
        task.status = TaskStatus.IN_PROGRESS
        
        try:
            url = f"{GATEWAY_BASE}/{agent.name}/tasks/send"
            payload = {
                "id": task.task_id,
                "message": {
                    "role": "user",
                    "parts": [{"kind": "text", "text": task.description}]
                }
            }
            
            print(f"[distributor] executing {task.task_id} on {agent.name}")
            
            resp = await http.post(url, json=payload, timeout=60)
            resp.raise_for_status()
            
            data = resp.json()
            state = data.get("status", {}).get("state", "unknown")
            task.completed_at = datetime.utcnow().isoformat()
            
            if state == "completed":
                parts = data.get("result", {}).get("parts", [])
                return "\n".join(p["text"] for p in parts if p.get("kind") == "text")
            else:
                return None
                
        except Exception as exc:
            print(f"[distributor] task {task.task_id} failed: {exc}")
            task.completed_at = datetime.utcnow().isoformat()
            return None


# ══════════════════════════════════════════════════════════════════════════════
# Pattern 3: Multi-Agent Result Synthesizer
# ══════════════════════════════════════════════════════════════════════════════

class ResultSynthesizer:
    """
    Synthesizes results from multiple agents using various strategies:
    - Consensus building
    - Weighted voting
    - Expert prioritization
    - Conflict resolution
    """

    async def synthesize(self, request: SynthesisRequest) -> SynthesisResult:
        """
        Synthesize multiple agent results into a coherent answer.
        """
        print(f"[synthesizer] processing {request.synthesis_id} "
              f"| type: {request.synthesis_type}")
        
        if request.synthesis_type == "consensus":
            return await self._consensus_synthesis(request)
        elif request.synthesis_type == "weighted":
            return await self._weighted_synthesis(request)
        elif request.synthesis_type == "voting":
            return await self._voting_synthesis(request)
        else:
            return await self._hierarchical_synthesis(request)

    async def _consensus_synthesis(self, request: SynthesisRequest) -> SynthesisResult:
        """
        Build consensus by identifying common themes and resolving conflicts.
        """
        results_text = "\n\n".join([
            f"Agent {agent_id}:\n{result}" 
            for agent_id, result in request.agent_results.items()
        ])
        
        prompt = f"""You are a consensus builder. Given multiple agent responses to the same query, identify:
1. Common themes and agreements
2. Key differences or conflicts
3. The most accurate and comprehensive answer

Original query: {request.original_query}

Agent responses:
{results_text}

Provide a synthesized consensus answer that incorporates the best elements from all responses while acknowledging any significant disagreements."""
        
        resp = claude.messages.create(
            model=MODEL,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return SynthesisResult(
            synthesis_id=request.synthesis_id,
            final_answer=resp.content[0].text,
            confidence_score=0.8,
            agent_contributions={agent_id: 1.0/len(request.agent_results) 
                               for agent_id in request.agent_results},
            conflict_resolution="consensus_building",
            metadata={"synthesis_type": "consensus"}
        )

    async def _weighted_synthesis(self, request: SynthesisRequest) -> SynthesisResult:
        """
        Weighted synthesis based on agent expertise and historical performance.
        """
        # For now, equal weights - in production would use performance metrics
        weights = {agent_id: 1.0/len(request.agent_results) 
                 for agent_id in request.agent_results}
        
        results_text = "\n\n".join([
            f"Agent {agent_id} (weight: {weights[agent_id]:.2f}):\n{result}" 
            for agent_id, result in request.agent_results.items()
        ])
        
        prompt = f"""You are a weighted synthesizer. Combine these weighted agent responses into a final answer.

Original query: {request.original_query}

Weighted agent responses:
{results_text}

Provide a final answer that gives more influence to higher-weighted responses while still considering all inputs."""
        
        resp = claude.messages.create(
            model=MODEL,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return SynthesisResult(
            synthesis_id=request.synthesis_id,
            final_answer=resp.content[0].text,
            confidence_score=0.75,
            agent_contributions=weights,
            conflict_resolution="weighted_combination",
            metadata={"synthesis_type": "weighted"}
        )

    async def _voting_synthesis(self, request: SynthesisRequest) -> SynthesisResult:
        """
        Voting-based synthesis where majority positions are favored.
        """
        results_text = "\n\n".join([
            f"Agent {agent_id}:\n{result}" 
            for agent_id, result in request.agent_results.items()
        ])
        
        prompt = f"""You are implementing a voting-based synthesis. Identify majority positions and minority viewpoints in these agent responses.

Original query: {request.original_query}

Agent responses:
{results_text}

Provide a final answer that reflects majority consensus while acknowledging significant minority viewpoints."""
        
        resp = claude.messages.create(
            model=MODEL,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return SynthesisResult(
            synthesis_id=request.synthesis_id,
            final_answer=resp.content[0].text,
            confidence_score=0.7,
            agent_contributions={agent_id: 1.0/len(request.agent_results) 
                               for agent_id in request.agent_results},
            conflict_resolution="majority_voting",
            metadata={"synthesis_type": "voting"}
        )

    async def _hierarchical_synthesis(self, request: SynthesisRequest) -> SynthesisResult:
        """
        Hierarchical synthesis where certain agents have priority based on expertise.
        """
        # Priority order: research > analysis > synthesis > validation
        priority_order = ["research", "analysis", "synthesis", "validation"]
        
        sorted_results = sorted(
            request.agent_results.items(),
            key=lambda x: priority_order.index(x[0].split("-")[0]) if x[0].split("-")[0] in priority_order else 999
        )
        
        results_text = "\n\n".join([
            f"Agent {agent_id} (priority: {i+1}):\n{result}" 
            for i, (agent_id, result) in enumerate(sorted_results)
        ])
        
        prompt = f"""You are implementing hierarchical synthesis. Higher-priority agents should be given more weight, but all inputs should be considered.

Original query: {request.original_query}

Hierarchical agent responses (higher priority = more weight):
{results_text}

Provide a final answer that prioritizes higher-priority inputs while incorporating valuable insights from all levels."""
        
        resp = claude.messages.create(
            model=MODEL,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return SynthesisResult(
            synthesis_id=request.synthesis_id,
            final_answer=resp.content[0].text,
            confidence_score=0.85,
            agent_contributions={agent_id: 1.0/len(request.agent_results) 
                               for agent_id, request.agent_results},
            conflict_resolution="hierarchical_priority",
            metadata={"synthesis_type": "hierarchical"}
        )


# ══════════════════════════════════════════════════════════════════════════════
# Master Coordinator - Main Orchestration Logic
# ══════════════════════════════════════════════════════════════════════════════

class MasterCoordinator:
    """
    Master coordinator implementing advanced multi-agent orchestration patterns:
    - Hierarchical supervision
    - Parallel task execution
    - Intelligent load balancing
    - Result synthesis with conflict resolution
    """

    def __init__(self) -> None:
        self.registry = EnhancedWorkerRegistry()
        self.distributor = TaskDistributor(self.registry)
        self.synthesizer = ResultSynthesizer()

    async def discover_agents(self, http: httpx.AsyncClient) -> None:
        """
        Discover all specialized agents via their agent cards.
        """
        agent_configs = [
            ("research-agent", "localhost:9998/research", ["research", "search", "investigation"]),
            ("analysis-agent", "localhost:9997/analysis", ["analysis", "data-analysis", "reasoning"]),
            ("synthesis-agent", "localhost:9996/synthesis", ["synthesis", "integration", "summary"]),
            ("validation-agent", "localhost:9995/validation", ["validation", "quality-check", "review"]),
        ]

        for agent_id, route_path, skills in agent_configs:
            try:
                url = f"{GATEWAY_BASE}/{route_path}/.well-known/agent.json"
                resp = await http.get(url, timeout=5)
                resp.raise_for_status()
                card = resp.json()

                agent = AgentCapability(
                    agent_id=agent_id,
                    name=card.get("name", agent_id),
                    skills=skills + [s.get("id") for s in card.get("skills", [])],
                    max_concurrent_tasks=3
                )
                self.registry.register_agent(agent)

            except Exception as exc:
                print(f"[discovery] could not reach {agent_id}: {exc}")
                # Create fallback agent
                agent = AgentCapability(
                    agent_id=agent_id,
                    name=agent_id,
                    skills=skills,
                    max_concurrent_tasks=3
                )
                self.registry.register_agent(agent)

    async def process_complex_query(self, user_query: str, 
                                  synthesis_type: str = "consensus") -> str:
        """
        Process a complex query using multi-agent orchestration.
        """
        print(f"\n{'='*60}")
        print(f"[master_coordinator] query: {user_query}")
        print(f"{'='*60}")

        async with httpx.AsyncClient() as http:
            # Discover agents
            await self.discover_agents(http)

            # Analyze query and create subtasks
            subtasks = await self._decompose_query(user_query)

            # Enqueue tasks
            for task in subtasks:
                self.distributor.enqueue_task(task)

            # Distribute and execute tasks
            completed = await self.distributor.distribute_tasks(http)

            # Collect results
            agent_results = {
                task.task_id: task.result 
                for task in self.distributor.active_tasks.values() 
                if task.task_id in completed
            }

            # Synthesize results
            if len(agent_results) > 1:
                synthesis_request = SynthesisRequest(
                    synthesis_id=f"synth-{uuid.uuid4().hex[:8]}",
                    original_query=user_query,
                    agent_results=agent_results,
                    synthesis_type=synthesis_type
                )
                synthesis_result = await self.synthesizer.synthesize(synthesis_request)

                final_output = f"""{synthesis_result.final_answer}

---
**Multi-Agent Synthesis**
- Method: {synthesis_result.conflict_resolution}
- Agents involved: {len(agent_results)}
- Confidence: {synthesis_result.confidence_score:.1%}
"""
            else:
                final_output = list(agent_results.values())[0] if agent_results else "No results generated"

            return final_output

    async def _decompose_query(self, query: str) -> List[ DistributedTask]:
        """
        Decompose a complex query into subtasks for different specialized agents.
        """
        resp = claude.messages.create(
            model=MODEL,
            max_tokens=512,
            system="""You are a task decomposition expert. Given a user query, 
            break it down into subtasks that can be handled by specialized agents.
            
            Return a JSON array of subtasks:
            [
              {
                "task_id": "unique_id",
                "description": "specific task description",
                "required_skills": ["skill1", "skill2"],
                "priority": "HIGH|MEDIUM|LOW"
              }
            ]
            
            Available agent types:
            - research: for information gathering and investigation
            - analysis: for data analysis and reasoning
            - synthesis: for combining information
            - validation: for quality checking and review""",
            messages=[{"role": "user", "content": f"Decompose this query: {query}"}]
        )

        try:
            raw = resp.content[0].text.strip()
            data = json.loads(raw)

            tasks = []
            for i, t in enumerate(data):
                priority = TaskPriority.MEDIUM
                if t.get("priority") == "HIGH":
                    priority = TaskPriority.HIGH
                elif t.get("priority") == "CRITICAL":
                    priority = TaskPriority.CRITICAL
                elif t.get("priority") == "LOW":
                    priority = TaskPriority.LOW

                task = DistributedTask(
                    task_id=t.get("task_id", f"task-{uuid.uuid4().hex[:8]}"),
                    description=t["description"],
                    required_skills=t.get("required_skills", ["research"]),
                    priority=priority
                )
                tasks.append(task)

            print(f"[decomposition] created {len(tasks)} subtasks")
            return tasks

        except (json.JSONDecodeError, KeyError) as exc:
            print(f"[decomposition] error: {exc}, creating single task")
            # Fallback: single task for research agent
            return [DistributedTask(
                task_id=f"task-{uuid.uuid4().hex[:8]}",
                description=query,
                required_skills=["research"],
                priority=TaskPriority.MEDIUM
            )]


# ══════════════════════════════════════════════════════════════════════════════
# CLI Interface
# ══════════════════════════════════════════════════════════════════════════════

async def main():
    """Main entry point for the master coordinator."""
    coordinator = MasterCoordinator()

    # Example complex queries
    test_queries = [
        "Analyze the current state of artificial intelligence, including recent breakthroughs, ethical considerations, and future implications",
        "Compare different approaches to renewable energy adoption and provide recommendations for policy makers",
        "Investigate the impact of remote work on urban development and economic patterns"
    ]

    for query in test_queries:
        result = await coordinator.process_complex_query(query, synthesis_type="consensus")
        print(f"\n[FINAL ANSWER]\n{result}\n{'─'*60}")
        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())