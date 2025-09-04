from typing import Dict, Any
from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType

class AgentExecutor:
    def __init__(self, *, agent, assembler, inference, telemetry, memory, prompt):
        self.agent = agent
        self.assembler = assembler           # function assemble_ctx or service with .build()
        self.inf = inference
        self.tel = telemetry
        self.memory = memory                 # must expose .sessions (SessionManager)
        self.prompt = prompt                 # NEW

    # --- helpers ---------------------------------------------------------
    async def _build_ctx(self, *, mode: str, input_payload: dict,
                         include_history: bool, overrides: dict | None = None,
                         services: dict | None = None):
        kwargs = {
            "session_id": input_payload.get("session_id") or "autogen",
            "agent": self.agent,
            "sessions": self.memory.sessions,
            "mode": mode,
            "input_payload": input_payload,
            "include_history": include_history,
            "overrides": overrides or {},
            "services": services or {},
        }
        # service-style
        if hasattr(self.assembler, "build"):
            maybe = self.assembler.build(**kwargs)
            return await maybe if hasattr(maybe, "__await__") else maybe
        # function-style (assemble_ctx)
        return self.assembler(**kwargs)

    def _extract_msg_fields(self, m):
        sid = getattr(m, "session_id", None) or "autogen"
        turn = getattr(m, "turn_number", None)
        turn = 0 if turn is None else int(turn)
        content = getattr(m, "content", "")
        context = getattr(m, "context", {}) or {}
        return sid, turn, content, context

    # --- routing ---------------------------------------------------------
    async def execute(self, *, engine: str, mode: str, inputs):
        if engine == "autogen":
            msg = inputs[-1] if isinstance(inputs, list) else inputs
            if mode == "stream":
                return await self._stream_chat(msg)  # return async iterator
            return await self._chat(msg)       # return AgentMessage
        return await self._workflow(inputs)    # return dict

    # --- paths -----------------------------------------------------------
    async def _chat(self, msg: AgentMessage):
        sid, turn, content, ctx0 = self._extract_msg_fields(msg)
        ctx = await self._build_ctx(
            mode="chat",
            input_payload={"content": content, "session_id": sid, "turn_number": turn},
            include_history=True,
            overrides={"meta": {"port": "autogen"}},
            services={"inference": self.inf, "telemetry": self.tel, "memory": self.memory, "prompt": self.prompt}
        )
        # ✅ Unified: Use agent.compose_prompt for both chat and stream
        self.agent.compose_prompt(ctx)
        out = await self.agent._brain(ctx)
        
        # Use to_user_payload() if available to ensure no telemetry leaks through
        if hasattr(out, 'to_user_payload'):
            user_payload = out.to_user_payload()
            content_to_store = user_payload["content"]
        else:
            content_to_store = out["reply"]
        
        self.memory.append(sid, "assistant", content_to_store)
        return AgentMessage(
            sender=self.agent.name,
            message_type=MessageType.RESPONSE,
            content=content_to_store,
            context=ctx0,
            session_id=sid,
            turn_number=turn + 1
        )

    async def _stream_chat(self, msg: AgentMessage):
        sid, turn, content, _ = self._extract_msg_fields(msg)
        ctx = await self._build_ctx(
            mode="stream",
            input_payload={"content": content, "session_id": sid, "turn_number": turn},
            include_history=True,
            overrides={"meta": {"port": "autogen"}},
            services={"inference": self.inf, "telemetry": self.tel, "memory": self.memory, "prompt": self.prompt}
        )
        # ✅ Unified: Use agent.compose_prompt for both chat and stream
        prompt = self.agent.compose_prompt(ctx)
        agen = await self.inf.call(
            agent_name=self.agent.name,
            content=prompt,
            operation="stream",
            overrides=ctx.get("limits", {}),
            session_id=sid
        )
        return agen

    async def _workflow(self, inputs: Dict[str, Any]):
        sid = inputs.get("session_id", "workflow")
        ctx = await self._build_ctx(
            mode="workflow",
            input_payload=inputs | {"session_id": sid},
            include_history=False,
            overrides={"meta": {"port": "langgraph"}},
            services={"inference": self.inf, "telemetry": self.tel, "memory": self.memory, "prompt": self.prompt}
        )
        out = await self.agent._brain(ctx)
        
        # Use to_user_payload() if available to ensure no telemetry leaks through
        if hasattr(out, 'to_user_payload'):
            user_payload = out.to_user_payload()
            content_to_return = user_payload["content"]
            metadata_to_return = user_payload.get("metadata", {})
        else:
            content_to_return = out["reply"]
            metadata_to_return = out.get("metadata", {})
        
        return {
            f"{self.agent.name.lower()}_output": content_to_return,
            f"{self.agent.name.lower()}_metadata": metadata_to_return,
            f"{self.agent.name.lower()}_artifacts": out.get("artifacts", {}),
        }
