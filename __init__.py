"""Hermes plugin entrypoint for uirizz. Registers the bundled skill, hook, and tool."""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))



from hermes_sdk import Plugin
from uirizz_plugin import hermes_adapter as _sdk

plugin = Plugin()
_sdk.activate(plugin)
_sdk.register_skills(plugin, Path(__file__).resolve().parent)


class _Declarations:
    def register_tool(self, *, output_schema=None, **kwargs):
        _sdk.add_tool(plugin, **kwargs)


from uirizz_plugin.tools import register_tools
register_tools(_Declarations())

from hermes_sdk import HookContext, tool, turn
from hermes_sdk.hooks import AddContext, ToolBlock
from uirizz_plugin import hooks as _hooks


def _payload(event):
    payload = _sdk.event_payload(event)
    present = getattr(event, "present", None)
    if present is not None and "args" in payload and "args" not in present:
        payload.pop("args")
    return payload


@plugin.on(turn.before_start)
def uirizz_before_turn(ctx: HookContext, event):
    with _sdk.bind(ctx.services):
        result = _hooks.pre_llm_call(**_payload(event))
    if isinstance(result, dict) and result.get("context"):
        return AddContext(result["context"])
    return None


@plugin.on(tool.before_call)
def uirizz_before_tool(ctx: HookContext, event):
    with _sdk.bind(ctx.services):
        result = _hooks.pre_tool_call(**_payload(event))
    if result:
        return ToolBlock(message=result["message"])
    return None


@plugin.on(tool.finished)
def uirizz_after_tool(ctx: HookContext, event):
    with _sdk.bind(ctx.services):
        _hooks.post_tool_call(**_payload(event))
