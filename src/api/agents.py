"""Agent endpoints for managing virtual agents."""

from fastapi import APIRouter
from typing import List

from src.models.agent import Agent, AgentPersonality, ALL_AGENTS

router = APIRouter()


@router.get("/", response_model=List[Agent])
async def list_agents():
    """List all available agents."""
    return [
        Agent(
            id=agent.id,
            name=agent.name,
            name_ar=agent.name_ar,
            gender=agent.gender,
            avatar_url=agent.avatar_url
        )
        for agent in ALL_AGENTS
    ]


@router.get("/random", response_model=Agent)
async def get_random_agent():
    """Get a random agent."""
    agent = Agent.get_random()
    return Agent(
        id=agent.id,
        name=agent.name,
        name_ar=agent.name_ar,
        gender=agent.gender,
        avatar_url=agent.avatar_url
    )


@router.get("/{agent_id}")
async def get_agent(agent_id: str):
    """Get a specific agent by ID."""
    agent = Agent.get_by_id(agent_id)
    if not agent:
        return {"error": "Agent not found"}
    return Agent(
        id=agent.id,
        name=agent.name,
        name_ar=agent.name_ar,
        gender=agent.gender,
        avatar_url=agent.avatar_url
    )
