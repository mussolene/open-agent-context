from __future__ import annotations

from typing import Any, cast

from oacs.context.capsule import ContextCapsule, ContextCapsuleExport
from oacs.context.reducer import select_memories_for_token_budget
from oacs.core.errors import NotFound
from oacs.core.json import hash_json
from oacs.core.time import now_iso
from oacs.crypto.payload_codec import PayloadCodec
from oacs.identity.policy import PolicyEngine
from oacs.memory.models import MemoryRecord
from oacs.memory.retrieval import tokens
from oacs.memory.service import MemoryService
from oacs.rules.engine import RuleEngine
from oacs.skills.registry import SkillRegistry
from oacs.storage.repositories import Repository
from oacs.tools.registry import ToolRegistry


class ContextBuilder:
    def __init__(
        self,
        repo: Repository,
        memory: MemoryService,
        rules: RuleEngine,
        skills: SkillRegistry,
        tools: ToolRegistry,
        policy: PolicyEngine,
        codec: PayloadCodec,
        *,
        read_only: bool = False,
    ):
        self.repo = repo
        self.read_only = read_only
        self.memory = memory
        self.rules = rules
        self.skills = skills
        self.tools = tools
        self.policy = policy
        self.codec = codec
        self.last_warnings: list[dict[str, object]] = []
        self.last_memories: list[MemoryRecord] = []

    def build(
        self,
        intent: str,
        actor_id: str | None,
        agent_id: str | None = None,
        scope: list[str] | None = None,
        token_budget: int = 4000,
        task_id: str | None = None,
        strict: bool = False,
        query: str | None = None,
        integration_relevance: bool = False,
    ) -> ContextCapsule:
        requested_scope = scope or []
        self.last_warnings = []
        self.last_memories = []
        self.policy.require(actor_id, "context.build", scope=requested_scope, namespace="default")
        retrieved_memories = self.memory.query(
            query or intent, actor_id, requested_scope, strict=strict
        )
        if integration_relevance and query:
            terms = {word for word in tokens(query) if len(word) >= 4} - {
                "oacs",
                "this",
                "that",
                "with",
                "from",
                "what",
                "which",
                "проект",
                "проверь",
                "давай",
                "нашего",
                "если",
                "чтобы",
                "есть",
            }
            minimum = 2 if len(terms) >= 6 else 1
            retrieved_memories = [
                memory
                for memory in retrieved_memories
                if len(terms & tokens(memory.content.text)) >= minimum
            ]
        memories, budget_usage = select_memories_for_token_budget(retrieved_memories, token_budget)
        self.last_memories = list(memories)
        self.last_warnings = list(self.memory.last_warnings)
        if budget_usage["skipped_memories"]:
            self.last_warnings.append(
                {
                    "type": "ReferenceMemoryBudgetApplied",
                    "token_budget": token_budget,
                    **budget_usage,
                    "estimator": "whitespace_tokens_for_reference_memory_lines",
                    "standard_boundary": "python_reference_selection_policy",
                }
            )
        rules = self.rules.check("context.build", {"memories": [m.model_dump() for m in memories]})
        skills = [
            skill
            for skill in ([] if self.read_only else self.skills.list())
            if self.policy.allows(
                actor_id,
                "skill.run",
                scope=skill.scope or requested_scope,
                namespace=skill.namespace,
                skill=skill.id,
            )
            or self.policy.allows(
                actor_id,
                "skill.run",
                scope=skill.scope or requested_scope,
                namespace=skill.namespace,
                skill=skill.name,
            )
        ]
        tools = [
            tool
            for tool in ([] if self.read_only else self.tools.list())
            if self.policy.allows(
                actor_id,
                "tool.call",
                scope=tool.scope or requested_scope,
                namespace=tool.namespace,
                tool=tool.id,
            )
            or self.policy.allows(
                actor_id,
                "tool.call",
                scope=tool.scope or requested_scope,
                namespace=tool.namespace,
                tool=tool.name,
            )
        ]
        capsule = ContextCapsule(
            purpose=intent,
            task_id=task_id,
            actor_id=actor_id,
            agent_id=agent_id,
            scope=requested_scope,
            token_budget=token_budget,
            included_memories=[m.id for m in memories],
            included_rules=[r.rule_id for r in rules],
            included_skills=[s.id for s in skills[:4]],
            included_tools=[t.id for t in tools],
            evidence_refs=sorted({ref for m in memories for ref in m.evidence_refs}),
            forbidden_assumptions=["D3-D5 memory is not factual evidence"],
            permissions={
                "memory.query": True,
                "memory.commit": False,
                "tool.execute.read": not self.read_only,
                "tool.execute.write": False,
            },
        ).seal()
        if not self.read_only:
            self._save(capsule)
        return capsule

    def read(self, capsule_id: str, actor_id: str | None) -> ContextCapsule:
        self.policy.require(actor_id, "context.read")
        return self._load(capsule_id)

    def export_capsule(self, capsule_id: str, actor_id: str | None) -> ContextCapsuleExport:
        self.policy.require(actor_id, "context.export")
        capsule = self._load(capsule_id)
        return ContextCapsuleExport.create(capsule, self._integrity_key())

    def explain(self, capsule_id: str, actor_id: str | None) -> dict[str, object]:
        self.policy.require(actor_id, "context.explain")
        capsule = self._load(capsule_id)
        return {
            "capsule_id": capsule.id,
            "purpose": capsule.purpose,
            "included_memories": capsule.included_memories,
            "included_rules": capsule.included_rules,
            "included_skills": capsule.included_skills,
            "included_tools": capsule.included_tools,
            "forbidden_assumptions": capsule.forbidden_assumptions,
        }

    def import_capsule(self, payload: dict[str, object], actor_id: str | None) -> ContextCapsule:
        self.policy.require(actor_id, "context.import")
        if payload.get("export_type") == "context_capsule_export":
            export = ContextCapsuleExport.model_validate(payload)
            export.validate_integrity(self._integrity_key())
            capsule = export.capsule
        else:
            capsule = ContextCapsule.model_validate(payload)
            capsule.validate_checksum()
        self._save(capsule)
        return capsule

    def validate_payload(self, payload: dict[str, object]) -> dict[str, object]:
        if payload.get("export_type") == "context_capsule_export":
            export = ContextCapsuleExport.model_validate(payload)
            export.validate_integrity(self._integrity_key())
            return {
                "valid": True,
                "id": export.capsule.id,
                "version": export.version,
                "export_type": export.export_type,
                "integrity": export.integrity.model_dump(),
            }
        capsule = ContextCapsule.model_validate(payload)
        capsule.validate_checksum()
        return {
            "valid": True,
            "id": capsule.id,
            "version": capsule.version,
            "export_type": "context_capsule",
        }

    def set_status(self, capsule_id: str, actor_id: str | None, status: str) -> dict[str, object]:
        self.policy.require(actor_id, _status_operation(status))
        row = self.repo.get(capsule_id)
        if not row:
            raise NotFound(f"context capsule not found: {capsule_id}")
        row["status"] = status
        row["updated_at"] = now_iso()
        self.repo.save(row)
        return {"id": capsule_id, "status": status}

    def reduce(self, capsule_id: str, actor_id: str | None, max_memories: int) -> ContextCapsule:
        from oacs.context.reducer import reduce_capsule

        self.policy.require(actor_id, "context.reduce")
        return reduce_capsule(self._load(capsule_id), max_memories)

    def expand(self, capsule_id: str, actor_id: str | None) -> ContextCapsule:
        self.policy.require(actor_id, "context.expand")
        return self._load(capsule_id)

    def _load(self, capsule_id: str) -> ContextCapsule:
        row = self.repo.get(capsule_id)
        payload = self.codec.decode(
            row["payload_nonce"],
            row["payload_ciphertext"],
            str(row["payload_aad"]).encode("utf-8"),
        )
        return ContextCapsule(**cast(dict[str, Any], payload))

    def _save(self, capsule: ContextCapsule) -> None:
        payload = capsule.model_dump()
        aad = f"context:{capsule.id}".encode()
        encoded = self.codec.encode(payload, aad)
        now = now_iso()
        self.repo.save(
            {
                "id": capsule.id,
                "purpose": capsule.purpose,
                "task_id": capsule.task_id,
                "actor_id": capsule.actor_id,
                "agent_id": capsule.agent_id,
                "scope": capsule.scope,
                "token_budget": capsule.token_budget,
                "payload_ciphertext": encoded.ciphertext,
                "payload_nonce": encoded.nonce,
                "payload_aad": aad.decode("utf-8"),
                "checksum": capsule.checksum,
                "status": "active",
                "namespace": "default",
                "owner_actor_id": capsule.actor_id,
                "created_at": now,
                "updated_at": now,
                "content_hash": hash_json(payload),
            }
        )

    def _integrity_key(self) -> bytes:
        return self.codec.master_key or b"\x00" * 32


def _status_operation(status: str) -> str:
    if status == "locked":
        return "context.lock"
    if status == "mounted":
        return "context.mount"
    if status == "active":
        return "context.unmount"
    return "context.lock"
