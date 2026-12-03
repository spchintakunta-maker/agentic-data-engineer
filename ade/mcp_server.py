"""Expose a single ADE assignment to an MCP client over stdio."""
import json
from pathlib import Path

from .runtime import completion, leased, packet, tool_call


async def serve(store, packet_path, source=None, metadata=None):
    try:
        from mcp import types
        from mcp.server import Server
        from mcp.server.stdio import stdio_server
    except ImportError as exc:
        raise ValueError("Install ADE with the mcp extra") from exc

    saved = json.loads(Path(packet_path).read_text())
    saved = saved.get('result', saved)
    pid, jid, lease = (saved[key] for key in ('project_id', 'job_id', 'lease'))
    job = leased(store, pid, jid, lease)
    work = packet(store, pid, job, source, metadata)
    server = Server('ade-worker')

    @server.list_tools()
    async def definitions():
        leased(store, pid, jid, lease)
        schemas = [types.Tool(name=item['name'], description=item['description'],
                              inputSchema=item['input_schema']) for item in work['tools']]
        return schemas + [
            types.Tool(name='get_assignment', description='Read the instructions and scoped context.',
                       inputSchema={'type':'object','additionalProperties':False}),
            types.Tool(name='submit_result', description='Finish this assignment with its completion object.',
                       inputSchema={'type':'object','properties':{'result':{'type':'object'}},
                                    'required':['result'],'additionalProperties':False})]

    @server.call_tool()
    async def invoke(name, arguments):
        if name == 'get_assignment':
            leased(store, pid, jid, lease)
            value = {k: work[k] for k in ('agent','system','context','completion_contract')}
        elif name == 'submit_result':
            job = completion(store, pid, jid, lease, arguments['result'])
            value = {'job_id': jid, 'status': job['status']}
        else:
            value = tool_call(store, pid, jid, lease, name, arguments, source, metadata)
        return [types.TextContent(type='text', text=json.dumps(value))]

    async with stdio_server() as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())
