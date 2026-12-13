from agent_engine.agents.review_agent import ReviewAgent
from agent_engine.harness.agent_state import AgentState


class AgentLoop:
    """Execution loop for running an agent until completion or max iterations."""

    def __init__(self, agent: ReviewAgent, max_iterations: int = 3) -> None:
        self.agent = agent
        self.max_iterations = max_iterations

    def run(self, state: AgentState) -> AgentState:
        while state.iterations < self.max_iterations and state.status not in {"completed", "failed"}:
            state.iterations += 1
            state = self.agent.step(state)

        if state.status not in {"completed", "failed"}:
            state.status = "failed"
            state.errors.append("Max iterations reached before completion")

        return state
