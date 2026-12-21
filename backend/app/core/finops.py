"""KPI formulas and the cost simulator (pure functions, unit-tested).

IMPORTANT: the default unit prices are PLACEHOLDERS so the simulator is usable out of the box.
They are not official AWS / Meta / telecom tariffs. Replace them with figures from your own
provider price lists and invoices (Cost Simulator screen) before using the output for budgeting.
"""
from __future__ import annotations

from pydantic import BaseModel, Field

SIMULATOR_VOLUMES = [1_000, 3_000, 5_000, 10_000, 50_000]


class CostAssumptions(BaseModel):
    verified: bool = Field(default=False, description="Set true once every unit price below was checked against a real price list")
    ai_turns_per_conversation: float = Field(default=5, ge=0)
    input_tokens_per_turn: float = Field(default=1500, ge=0)
    output_tokens_per_turn: float = Field(default=200, ge=0)
    usd_per_million_input_tokens: float = Field(default=3.0, ge=0)
    usd_per_million_output_tokens: float = Field(default=15.0, ge=0)
    whatsapp_share: float = Field(default=0.8, ge=0, le=1, description="Share of conversations on WhatsApp")
    billable_templates_per_whatsapp_conversation: float = Field(default=0.3, ge=0)
    usd_per_whatsapp_template: float = Field(default=0.02, ge=0)
    voice_share: float = Field(default=0.1, ge=0, le=1)
    voice_minutes_per_call: float = Field(default=3, ge=0)
    usd_per_voice_minute_stt_tts: float = Field(default=0.04, ge=0)
    fixed_monthly_hosting_usd: float = Field(default=150, ge=0)
    usd_to_xaf: float = Field(default=600, gt=0)


def simulate_costs(assumptions: CostAssumptions, volumes: list[int] | None = None) -> list[dict]:
    a = assumptions
    rows = []
    for n in volumes or SIMULATOR_VOLUMES:
        llm = n * a.ai_turns_per_conversation * (
            a.input_tokens_per_turn * a.usd_per_million_input_tokens
            + a.output_tokens_per_turn * a.usd_per_million_output_tokens) / 1_000_000
        whatsapp = n * a.whatsapp_share * a.billable_templates_per_whatsapp_conversation * a.usd_per_whatsapp_template
        voice = n * a.voice_share * a.voice_minutes_per_call * a.usd_per_voice_minute_stt_tts
        total = llm + whatsapp + voice + a.fixed_monthly_hosting_usd
        rows.append({
            "conversations": n,
            "llm_usd": round(llm, 2), "whatsapp_usd": round(whatsapp, 2), "voice_usd": round(voice, 2),
            "hosting_usd": round(a.fixed_monthly_hosting_usd, 2), "total_usd": round(total, 2),
            "total_xaf": round(total * a.usd_to_xaf), "per_conversation_usd": round(total / n, 4) if n else 0.0,
            "per_conversation_xaf": round(total * a.usd_to_xaf / n, 1) if n else 0.0,
        })
    return rows


def estimate_llm_cost_usd(input_tokens: int, output_tokens: int, usd_in_per_m: float, usd_out_per_m: float) -> float:
    return round((input_tokens * usd_in_per_m + output_tokens * usd_out_per_m) / 1_000_000, 6)


def rate(numerator: float, denominator: float) -> float:
    """Percentage with one decimal; 0 when there is no data (never a division error, never a made-up value)."""
    return round(100.0 * numerator / denominator, 1) if denominator else 0.0


# KPI definitions (single source of truth, shown in the reports screen and docs):
KPI_DEFINITIONS = {
    "ai_resolution_rate": "resolved conversations with resolved_by='ai' / all resolved conversations",
    "escalation_rate": "conversations with at least one escalation / all conversations",
    "avg_first_response_seconds": "mean(first outbound message time - first inbound message time)",
    "booking_conversion": "appointments booked via AI / conversations classified as appointment_book",
    "cost_per_conversation": "sum(estimated AI cost) / conversations with at least one AI turn",
}
