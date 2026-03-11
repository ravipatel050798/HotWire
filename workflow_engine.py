"""
HotWire - Workflow Engine
Define and run multi-step automations from config.yaml.

Example config:
    workflows:
      daily_cleanup:
        - "organize Downloads by file type"
        - "delete all .tmp files in Downloads"
        - "move all screenshots from Desktop to Pictures/Screenshots"
"""

from typing import List, Dict, Any
from config import get_config
from intent_classifier import classify_intent
from task_engine.executor import TaskExecutor
from hotkey_listener import show_notification


class WorkflowEngine:
    """Run multi-step task chains defined in config."""

    def __init__(self):
        self.task_executor = TaskExecutor()

    def list_workflows(self) -> Dict[str, List[str]]:
        """Get all defined workflows from config."""
        config = get_config()
        return getattr(config, "workflows", {})

    def run_workflow(self, workflow_name: str) -> str:
        """
        Execute a named workflow step by step.
        Each step is classified and dispatched to the task engine.
        """
        workflows = self.list_workflows()
        name_lower = workflow_name.lower().strip()

        # Find the workflow
        matched_workflow = None
        matched_name = None
        for wf_name, steps in workflows.items():
            if wf_name.lower() == name_lower:
                matched_workflow = steps
                matched_name = wf_name
                break

        if not matched_workflow:
            available = ", ".join(workflows.keys()) if workflows else "none defined"
            return f"❌ Workflow '{workflow_name}' not found.\nAvailable: {available}"

        show_notification("HotWire", f"🔗 Running workflow: {matched_name} ({len(matched_workflow)} steps)")

        results = []
        for i, step_prompt in enumerate(matched_workflow, 1):
            show_notification("HotWire", f"⚙️ Step {i}/{len(matched_workflow)}: {step_prompt[:50]}...")

            # Classify and execute the step
            intent = classify_intent(step_prompt)
            if intent.is_local_task:
                result = self.task_executor.execute(intent.action, intent.params)
            else:
                result = f"⚠️ Step {i} is not a local task: '{step_prompt}'"

            results.append(f"Step {i}: {result}")

        # Build summary
        summary = f"✅ Workflow '{matched_name}' complete ({len(matched_workflow)} steps):\n"
        summary += "\n".join(f"  {r}" for r in results)

        show_notification("HotWire", f"✅ Workflow '{matched_name}' complete!")
        return summary

    @staticmethod
    def is_workflow_trigger(prompt: str) -> bool:
        """Check if a prompt is a workflow trigger."""
        lower = prompt.lower().strip()
        return lower.startswith("run ") or lower.startswith("execute workflow ")

    @staticmethod
    def extract_workflow_name(prompt: str) -> str:
        """Extract the workflow name from a trigger prompt."""
        lower = prompt.lower().strip()
        if lower.startswith("run "):
            return lower[4:].strip()
        if lower.startswith("execute workflow "):
            return lower[17:].strip()
        return prompt.strip()
