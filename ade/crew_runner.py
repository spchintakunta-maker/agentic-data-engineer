"""One CrewAI agent per ADE job. ADE owns memory, tool permissions and completion."""
from contextlib import contextmanager
import json
import os

from .store import AGENTS, WORKFLOW, event, require


def load_framework():
    # Set these before importing CrewAI, which initializes its telemetry on import.
    os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
    os.environ["CREWAI_TRACING_ENABLED"] = "false"
    try:
        from crewai import Agent, BaseLLM
        from crewai.tools import tool
    except ImportError as exc:
        raise ValueError("Install ADE with the crewai extra or set ADE_RUNNER=direct") from exc
    return Agent, BaseLLM, tool


@contextmanager
def _untraced_execution():
    from crewai.execution import begin_execution, end_execution

    # A scoped opt-out also skips the first-run trace listener for standalone tasks.
    token = begin_execution(tracing=False)
    try:
        yield
    finally:
        end_execution(token)


@_untraced_execution()
def run_job(framework, provider, store, packet, source, metadata):
    from .runtime import leased, tool_call

    Agent, BaseLLM, tool = framework
    pid, jid, lease = (packet[key] for key in ('project_id', 'job_id', 'lease'))
    calls = 0

    class JobModel(BaseLLM):
        def supports_function_calling(self):
            return False  # CrewAI's text-based tool loop invokes the scoped bridge below.

        def call(self, messages, **kwargs):
            nonlocal calls
            leased(store, pid, jid, lease)
            require(calls < WORKFLOW['max_tool_rounds'], 'Model call budget exhausted')
            calls += 1
            if isinstance(messages, str):
                messages = [{'role': 'user', 'content': messages}]
            system = '\n'.join(m['content'] for m in messages if m['role'] == 'system')
            turns = [m for m in messages if m['role'] != 'system']
            text, _, _, usage = provider.send(system, turns, [])
            with store.edit(pid) as project:
                event(project, 'model_response', job=jid, attempt_id=packet['context']['attempt_id'],
                      runner='crewai', usage=usage, text=text, tool_calls=[])
            return text

    @tool('ade_tool')
    def scoped_tool(name: str, arguments_json: str) -> str:
        """Call a listed ADE tool. Supply its name and a JSON object encoded as a string."""
        arguments = json.loads(arguments_json)
        require(isinstance(arguments, dict), 'Tool arguments must be a JSON object')
        return json.dumps(tool_call(store, pid, jid, lease, name, arguments, source, metadata))

    from crewai import Task
    from crewai.utilities.formatter import aggregate_raw_outputs_from_tasks
    from crewai.tasks.task_output import TaskOutput

    role = packet['agent']
    spec = AGENTS[role]
    agent = Agent(role=role, goal=spec['description'], backstory=packet['system'],
                  llm=JobModel(model=provider.model), tools=[scoped_tool],
                  allow_delegation=False, max_iter=WORKFLOW['max_tool_rounds'],
                  max_retry_limit=0, cache=False)
    context = dict(packet['context'])
    upstream = []
    for record in context.pop('dependency_results', []):
        label = 'Completed ADE job ' + record['job_id']
        prior = Task(description=label, expected_output='Recorded result')
        prior.output = TaskOutput(description=label, agent=record['agent'], raw=json.dumps(record))
        upstream.append(prior)
    prompt = json.dumps({'context': context, 'available_tools': packet['tools']})
    template = context.get('assignment', {}).get('task_template', {})
    deliverable = template.get('expected_output', spec['deliverable'])
    task = Task(agent=agent, description=spec['description'] + '\n' + prompt,
                expected_output=deliverable + ' as JSON: ' + json.dumps(packet['completion_contract']),
                context=upstream)
    return task.execute_sync(context=aggregate_raw_outputs_from_tasks(upstream)).raw
