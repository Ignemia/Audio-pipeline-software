"""Turns the nodes and wires of the audio graph into a frozen execution order."""

from .execution_plan_compiler import ExecutionPlanCompiler

__all__ = ["ExecutionPlanCompiler"]
