"""Groq-powered FROSTLINE AI Agent with tool calling and Hindsight memory grounding."""

from datetime import datetime, timezone
import json
import logging
from typing import Any, Optional
import uuid

from fastapi import HTTPException, status
from groq import AsyncGroq

from app.core.config import get_settings
from app.db.mongodb import get_database
from app.models.agent import AgentStructuredResponse
from app.models.memory import RecalledMemoryItem
from app.services.hindsight_service import hindsight_service

logger = logging.getLogger(__name__)

_AGENT_SYSTEM_PROMPT = """You are FROSTLINE, an industrial field-service maintenance intelligence agent.

CRITICAL RULES:
1. You MUST base historical claims strictly on tool outputs (Hindsight recalled memories and equipment/incident records). NEVER invent historical incidents, repair outcomes, timestamps, or technician observations.
2. If Hindsight recall returns no relevant memories, explicitly state that no relevant historical memory was found.
3. If Hindsight recall fails or is unavailable, state that historical memory could not be checked—never claim it was checked.
4. Clearly distinguish:
   - Confirmed historical facts (from verified records/memories)
   - Failed previous interventions (where symptoms recurred or verification failed)
   - Successful previous interventions (verified resolved)
   - Unverified hypotheses (for technician inspection)
5. Never conclude that an earlier repair is automatically the right fix. Frame recommendations as checks subject to technician judgment and safety procedures.
6. Only call the declared tools (`recall_hindsight_memories`, `get_equipment_profile`, `get_equipment_incident_history`). When you are ready to answer, output plain JSON text directly in your message content—never call a tool named `json`.

Return your final response as a JSON object with this exact schema:
{
  "answer": "Clear, concise engineering analysis and guidance",
  "historical_facts": ["Fact 1 with incident/equipment reference", "..."],
  "hypotheses": ["Hypothesis 1 clearly marked as unverified", "..."],
  "failed_interventions_noted": ["Intervention that failed or recurred", "..."],
  "successful_interventions_noted": ["Verified successful intervention", "..."],
  "recommended_checks": ["Actionable safety/diagnostic check 1", "..."],
  "referenced_incidents": ["INC-...", "..."]
}"""

_WITHOUT_MEMORY_SYSTEM_PROMPT = """You are an industrial maintenance assistant operating WITHOUT access to historical incident memory or Hindsight recall.
Analyze only the current incident description and basic equipment specification provided in the prompt.
Do NOT invent or assume any prior service visits, failed repairs, or historical outcomes.

Return your response as a JSON object with this exact schema:
{
  "answer": "General engineering analysis based only on the current incident",
  "historical_facts": [],
  "hypotheses": ["General diagnostic hypothesis 1", "..."],
  "failed_interventions_noted": [],
  "successful_interventions_noted": [],
  "recommended_checks": ["General diagnostic check 1", "..."],
  "referenced_incidents": []
}"""

_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "recall_hindsight_memories",
            "description": (
                "Search Hindsight persistent operational memory for historical maintenance "
                "incidents, investigations, failed or successful interventions, and outcomes."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural-language search query describing equipment, symptoms, or fault.",
                    },
                    "equipment_id": {
                        "type": "string",
                        "description": "Optional equipment ID such as CR-104 or PMP-201.",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_equipment_profile",
            "description": "Fetch registered equipment specifications, location, environment, and status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "equipment_id": {
                        "type": "string",
                        "description": "Unique equipment identifier (e.g. CR-104).",
                    }
                },
                "required": ["equipment_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_equipment_incident_history",
            "description": "Fetch structured incident records for a specific equipment ID from MongoDB.",
            "parameters": {
                "type": "object",
                "properties": {
                    "equipment_id": {
                        "type": "string",
                        "description": "Unique equipment identifier (e.g. CR-104).",
                    }
                },
                "required": ["equipment_id"],
            },
        },
    },
]


def _parse_agent_json(raw_text: str) -> dict[str, Any]:
    """Parse JSON from model output, handling markdown fences gracefully."""
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    return {
        "answer": raw_text.strip(),
        "historical_facts": [],
        "hypotheses": [],
        "failed_interventions_noted": [],
        "successful_interventions_noted": [],
        "recommended_checks": [],
        "referenced_incidents": [],
    }


class GroqAgentService:
    """Orchestrates Groq LLM tool-calling and Hindsight-grounded reasoning."""

    def _get_client(self) -> AsyncGroq:
        settings = get_settings()
        if not settings.groq_api_key or settings.groq_api_key.startswith("your-"):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GROQ_API_KEY is not configured on the backend.",
            )
        return AsyncGroq(api_key=settings.groq_api_key)

    async def _execute_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        organization_id: str,
        user_email: str,
        recalled_accumulator: list[RecalledMemoryItem],
        hindsight_errors: list[str],
    ) -> str:
        """Execute a backend-controlled tool call and return JSON string."""
        db = get_database()

        if tool_name == "recall_hindsight_memories":
            query = str(arguments.get("query", ""))
            eq_id = arguments.get("equipment_id")
            recall_resp = await hindsight_service.recall_memories(
                organization_id=organization_id,
                query=query,
                equipment_id=eq_id,
                limit=10,
                triggered_by=f"agent:{user_email}",
            )
            if not recall_resp.success:
                if recall_resp.error:
                    hindsight_errors.append(recall_resp.error)
                return json.dumps(
                    {
                        "success": False,
                        "error": recall_resp.error or "Hindsight recall failed",
                        "results": [],
                    }
                )
            recalled_accumulator.extend(recall_resp.results)
            return json.dumps(
                {
                    "success": True,
                    "bank_id": recall_resp.bank_id,
                    "count": len(recall_resp.results),
                    "results": [
                        {
                            "text": m.text,
                            "type": m.memory_type,
                            "document_id": m.document_id,
                            "occurred_start": m.occurred_start,
                            "metadata": m.metadata,
                        }
                        for m in recall_resp.results
                    ],
                }
            )

        if tool_name == "get_equipment_profile":
            eq_id = str(arguments.get("equipment_id", "")).strip().upper()
            doc = await db.equipment.find_one(
                {"organization_id": organization_id, "equipment_id": eq_id}
            )
            if not doc:
                return json.dumps({"found": False, "equipment_id": eq_id})
            return json.dumps(
                {
                    "found": True,
                    "equipment_id": doc["equipment_id"],
                    "name": doc["name"],
                    "category": doc["category"],
                    "manufacturer": doc["manufacturer"],
                    "model": doc["model"],
                    "location": doc["location"],
                    "operating_environment": doc["operating_environment"],
                    "status": doc["status"],
                }
            )

        if tool_name == "get_equipment_incident_history":
            eq_id = str(arguments.get("equipment_id", "")).strip().upper()
            docs = (
                await db.incidents.find(
                    {"organization_id": organization_id, "equipment_id": eq_id}
                )
                .sort("reported_at", -1)
                .limit(10)
                .to_list(length=10)
            )
            return json.dumps(
                {
                    "equipment_id": eq_id,
                    "count": len(docs),
                    "incidents": [
                        {
                            "incident_id": d["incident_id"],
                            "reported_at": d["reported_at"].isoformat(),
                            "symptoms": d["reported_symptoms"],
                            "severity": d["severity"],
                            "status": d["status"],
                            "intervention_performed": d.get("intervention_performed"),
                            "outcome_succeeded": d.get("outcome_succeeded"),
                            "verification_status": d.get("verification_status"),
                            "resolution": d.get("resolution"),
                        }
                        for d in docs
                    ],
                }
            )

        return json.dumps({"error": f"Unknown tool: {tool_name}"})

    async def run_with_memory(
        self,
        organization_id: str,
        user_id: str,
        user_email: str,
        message: str,
        equipment_id: Optional[str] = None,
        incident_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> AgentStructuredResponse:
        """Run the full FROSTLINE agent with Hindsight recall and Groq tool calling."""
        settings = get_settings()
        client = self._get_client()
        sid = session_id or f"SES-{uuid.uuid4().hex[:10].upper()}"
        eq_id = equipment_id.strip().upper() if equipment_id else None

        recalled_memories: list[RecalledMemoryItem] = []
        hindsight_errors: list[str] = []
        tool_calls_executed: list[str] = []

        # Proactive Hindsight recall so memory is always consulted even if model skips a call
        recall_query = f"{eq_id + ' ' if eq_id else ''}{message}".strip()
        initial_recall = await hindsight_service.recall_memories(
            organization_id=organization_id,
            query=recall_query,
            equipment_id=eq_id,
            limit=8,
            triggered_by=f"agent:{user_email}",
        )
        if initial_recall.success:
            recalled_memories.extend(initial_recall.results)
            tool_calls_executed.append("recall_hindsight_memories(initial)")
        elif initial_recall.error:
            hindsight_errors.append(initial_recall.error)

        context_lines = [f"User Request: {message}"]
        if eq_id:
            context_lines.append(f"Selected Equipment ID: {eq_id}")
        if incident_id:
            context_lines.append(f"Selected Incident ID: {incident_id}")

        if initial_recall.success:
            if initial_recall.results:
                mem_text = "\n".join(
                    f"- [{m.document_id or 'memory'}] {m.text}"
                    for m in initial_recall.results
                )
                context_lines.append(
                    f"Initial Hindsight Recall Results ({len(initial_recall.results)}):\n{mem_text}"
                )
            else:
                context_lines.append(
                    "Initial Hindsight Recall Results: 0 relevant memories found in Hindsight."
                )
        else:
            context_lines.append(
                f"Initial Hindsight Recall Status: FAILED ({initial_recall.error})."
            )

        messages: list[dict[str, Any]] = [
            {"role": "system", "content": _AGENT_SYSTEM_PROMPT},
            {"role": "user", "content": "\n\n".join(context_lines)},
        ]

        try:
            for _ in range(4):
                try:
                    completion = await client.chat.completions.create(
                        model=settings.groq_model,
                        messages=messages,
                        tools=_TOOLS,
                        tool_choice="auto",
                        temperature=0.2,
                        max_tokens=1800,
                    )
                except Exception as inner_exc:
                    if "tool_use_failed" in str(inner_exc):
                        completion = await client.chat.completions.create(
                            model=settings.groq_model,
                            messages=messages,
                            response_format={"type": "json_object"},
                            temperature=0.2,
                            max_tokens=1800,
                        )
                    else:
                        raise
                assistant_msg = completion.choices[0].message
                tool_calls = getattr(assistant_msg, "tool_calls", None)

                if not tool_calls:
                    parsed = _parse_agent_json(assistant_msg.content or "")
                    result = AgentStructuredResponse(
                        session_id=sid,
                        equipment_id=eq_id,
                        incident_id=incident_id,
                        answer=str(parsed.get("answer") or "No response generated."),
                        historical_facts=list(parsed.get("historical_facts") or []),
                        hypotheses=list(parsed.get("hypotheses") or []),
                        recommended_checks=list(parsed.get("recommended_checks") or []),
                        failed_interventions_noted=list(
                            parsed.get("failed_interventions_noted") or []
                        ),
                        successful_interventions_noted=list(
                            parsed.get("successful_interventions_noted") or []
                        ),
                        referenced_incidents=list(
                            parsed.get("referenced_incidents") or []
                        ),
                        recalled_memories=recalled_memories,
                        hindsight_used=initial_recall.success,
                        hindsight_error=hindsight_errors[0] if hindsight_errors else None,
                        tool_calls_executed=tool_calls_executed,
                        model_used=settings.groq_model,
                        generated_at=datetime.now(timezone.utc),
                    )
                    await self._save_session(
                        organization_id, user_id, sid, message, result
                    )
                    return result

                messages.append(
                    {
                        "role": "assistant",
                        "content": assistant_msg.content or "",
                        "tool_calls": [
                            {
                                "id": tc.id,
                                "type": "function",
                                "function": {
                                    "name": tc.function.name,
                                    "arguments": tc.function.arguments,
                                },
                            }
                            for tc in tool_calls
                        ],
                    }
                )

                for tc in tool_calls:
                    tool_name = tc.function.name
                    tool_calls_executed.append(tool_name)
                    try:
                        args = json.loads(tc.function.arguments or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    tool_output = await self._execute_tool(
                        tool_name=tool_name,
                        arguments=args,
                        organization_id=organization_id,
                        user_email=user_email,
                        recalled_accumulator=recalled_memories,
                        hindsight_errors=hindsight_errors,
                    )
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "name": tool_name,
                            "content": tool_output,
                        }
                    )

            # Final synthesis if loop exhausted
            final = await client.chat.completions.create(
                model=settings.groq_model,
                messages=messages,
                temperature=0.2,
                max_tokens=1800,
            )
            parsed = _parse_agent_json(final.choices[0].message.content or "")
            result = AgentStructuredResponse(
                session_id=sid,
                equipment_id=eq_id,
                incident_id=incident_id,
                answer=str(parsed.get("answer") or "No response generated."),
                historical_facts=list(parsed.get("historical_facts") or []),
                hypotheses=list(parsed.get("hypotheses") or []),
                recommended_checks=list(parsed.get("recommended_checks") or []),
                failed_interventions_noted=list(
                    parsed.get("failed_interventions_noted") or []
                ),
                successful_interventions_noted=list(
                    parsed.get("successful_interventions_noted") or []
                ),
                referenced_incidents=list(parsed.get("referenced_incidents") or []),
                recalled_memories=recalled_memories,
                hindsight_used=initial_recall.success,
                hindsight_error=hindsight_errors[0] if hindsight_errors else None,
                tool_calls_executed=tool_calls_executed,
                model_used=settings.groq_model,
                generated_at=datetime.now(timezone.utc),
            )
            await self._save_session(organization_id, user_id, sid, message, result)
            return result
        except HTTPException:
            raise
        except Exception as exc:
            logger.error("Groq agent execution failed: %s: %s", type(exc).__name__, exc)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Groq AI service error: {type(exc).__name__}",
            ) from exc

    async def run_without_memory(
        self,
        organization_id: str,
        equipment_id: str,
        symptoms: list[str],
        description: str,
    ) -> AgentStructuredResponse:
        """Scenario A: Run Groq analysis WITHOUT Hindsight recall or historical incidents."""
        settings = get_settings()
        client = self._get_client()
        db = get_database()
        eq_doc = await db.equipment.find_one(
            {"organization_id": organization_id, "equipment_id": equipment_id.upper()}
        )
        eq_summary = (
            f"{eq_doc['equipment_id']} ({eq_doc['name']}, {eq_doc['category']}, "
            f"{eq_doc['manufacturer']} {eq_doc['model']})"
            if eq_doc
            else equipment_id.upper()
        )
        prompt = (
            f"Equipment: {eq_summary}\n"
            f"Reported Symptoms: {', '.join(symptoms)}\n"
            f"Description: {description}\n"
            "Analyze this incident using only general engineering knowledge."
        )
        try:
            completion = await client.chat.completions.create(
                model=settings.groq_model,
                messages=[
                    {"role": "system", "content": _WITHOUT_MEMORY_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=1200,
            )
            parsed = _parse_agent_json(completion.choices[0].message.content or "")
            return AgentStructuredResponse(
                session_id=f"NOMEM-{uuid.uuid4().hex[:8].upper()}",
                equipment_id=equipment_id.upper(),
                answer=str(parsed.get("answer") or "No response generated."),
                historical_facts=[],
                hypotheses=list(parsed.get("hypotheses") or []),
                recommended_checks=list(parsed.get("recommended_checks") or []),
                failed_interventions_noted=[],
                successful_interventions_noted=[],
                referenced_incidents=[],
                recalled_memories=[],
                hindsight_used=False,
                tool_calls_executed=[],
                model_used=settings.groq_model,
                generated_at=datetime.now(timezone.utc),
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Groq AI service error: {type(exc).__name__}",
            ) from exc

    async def _save_session(
        self,
        organization_id: str,
        user_id: str,
        session_id: str,
        user_message: str,
        response: AgentStructuredResponse,
    ) -> None:
        db = get_database()
        now = datetime.now(timezone.utc)
        await db.agent_sessions.update_one(
            {"organization_id": organization_id, "session_id": session_id},
            {
                "$set": {
                    "user_id": user_id,
                    "equipment_id": response.equipment_id,
                    "incident_id": response.incident_id,
                    "updated_at": now,
                },
                "$setOnInsert": {"created_at": now},
                "$push": {
                    "turns": {
                        "user_message": user_message,
                        "agent_response": response.model_dump(mode="json"),
                        "timestamp": now,
                    }
                },
            },
            upsert=True,
        )


groq_agent_service = GroqAgentService()
