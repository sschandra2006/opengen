"""OpenGen SkillOpt Self-Evolving Prompt & Anti-Slop Optimizer."""
from opengen.skillopt.evaluator import SkillEvalCase, evaluate_candidate_output
from opengen.skillopt.optimizer import SkillOptimizer

__all__ = ["SkillEvalCase", "evaluate_candidate_output", "SkillOptimizer"]
