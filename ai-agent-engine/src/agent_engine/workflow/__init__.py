"""Legacy workflow compatibility module."""

from agent_engine.workflow.graph import GraphWorkflow
from agent_engine.workflow.review_workflow import build_review_workflow, run_review_workflow

__all__ = ["GraphWorkflow", "build_review_workflow", "run_review_workflow"]
