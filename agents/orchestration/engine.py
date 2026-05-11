"""
╔══════════════════════════════════════════════════════════════════════════════╗
║   FIFTH THIRD BANK — AGENTIC AI ORCHESTRATION ENGINE v1.0                   ║
║                                                                              ║
║   LangGraph-style multi-agent system for banking intelligence:               ║
║     1. FraudIntelAgent       — Real-time transaction scoring + SAR flags    ║
║     2. CreditRiskAgent       — PD/LGD/EAD + CECL provisioning alerts       ║
║     3. MarketRiskAgent       — VaR monitoring, FRTB, stress testing         ║
║     4. AMLComplianceAgent    — BSA/AML + CTR/SAR filing automation          ║
║     5. ModelGovernanceAgent  — SR 11-7, NIST AI RMF, drift monitoring       ║
║     6. RiskSynthesisAgent    — Enterprise risk summary + exec narrative      ║
║     7. RegQueryAgent         — GraphRAG over banking policy docs             ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from __future__ import annotations

import json
import random
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

import numpy as np


# ═══════════════════════════════════════════════════════════════════════════════
#  TYPED STATE & MESSAGE SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class BankingMessage:
    """Typed A2A message envelope — inter-agent communication."""
    msg_id:      str
    from_agent:  str
    to_agent:    str          # agent name, "BROADCAST", or "CRO_ESCALATION"
    msg_type:    str          # CONTEXT | ALERT | ESCALATION | DATA_RESPONSE | REGULATORY
    payload:     Dict[str, Any]
    priority:    int = 5      # 1=P1/Critical  5=Informational
    regulatory:  bool = False  # True = regulatory reporting required
    timestamp:   str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class TraceStep:
    """Single reasoning step in CoT + ReAct loop."""
    ts:          str
    agent:       str
    step_type:   str          # THOUGHT | ACTION | OBSERVATION | DECISION | FINAL
    content:     str
    tool_name:   Optional[str] = None
    tool_output: Optional[Any] = None
    duration_ms: Optional[int] = None


@dataclass
class HITLFlag:
    """Human-in-the-loop review — NIST AI RMF required for high-stakes decisions."""
    flag_id:     str
    agent:       str
    reason:      str
    severity:    str
    payload:     Dict[str, Any]
    sla_hours:   int
    regulatory:  bool = False
    created_ts:  str = field(default_factory=lambda: datetime.utcnow().isoformat())
    resolved:    bool = False


@dataclass
class AgentState:
    """Central execution state passed through the orchestration graph."""
    run_id:          str
    trigger:         str               # SCHEDULED | REAL_TIME | USER_QUERY | REGULATORY_CYCLE
    context:         Dict[str, Any]    # raw data from ingestion/lakehouse
    agent_outputs:   Dict[str, Any]    # keyed by agent name
    messages:        List[BankingMessage]
    trace:           List[TraceStep]
    alerts:          List[Dict]
    decisions:       List[Dict]
    hitl_queue:      List[HITLFlag]
    metadata:        Dict[str, Any]
    status:          str = "RUNNING"
    error:           Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════════════
#  AGENT MEMORY (episodic + semantic)
# ═══════════════════════════════════════════════════════════════════════════════

class AgentMemory:
    def __init__(self, name: str, capacity: int = 500):
        self.name     = name
        self._ep      = deque(maxlen=capacity)   # episodic
        self._sem     = {}                        # semantic keyword index
        self._lock    = threading.RLock()

    def remember(self, content: str, tags: List[str] = None, importance: float = 0.5) -> None:
        entry = {"ts": datetime.utcnow().isoformat(), "agent": self.name,
                 "content": content, "tags": tags or [], "importance": importance}
        with self._lock:
            self._ep.append(entry)
            for t in (tags or []):
                self._sem[t] = entry

    def recall_recent(self, n: int = 10) -> List[Dict]:
        with self._lock:
            return list(self._ep)[-n:]

    def recall_by_tag(self, tag: str) -> Optional[Dict]:
        with self._lock:
            return self._sem.get(tag)


# ═══════════════════════════════════════════════════════════════════════════════
#  BASE AGENT
# ═══════════════════════════════════════════════════════════════════════════════

class BankingAgent:
    """Abstract base — all Fifth Third Bank agents inherit from this."""

    def __init__(self, name: str, description: str,
                 tools: List[str], model: str = "claude-3-haiku-20240307"):
        self.name        = name
        self.description = description
        self.tools       = tools
        self.model       = model
        self.memory      = AgentMemory(name)
        self._calls      = 0
        self._tokens     = 0
        self._cost       = 0.0
        self._latency    = 0
        self._errors     = 0

    # ── Tracing ────────────────────────────────────────────────────────────
    def _think(self, s: AgentState, thought: str) -> None:
        s.trace.append(TraceStep(ts=datetime.utcnow().isoformat(), agent=self.name,
                                  step_type="THOUGHT", content=thought))

    def _act(self, s: AgentState, tool: str, inputs: Dict) -> Dict:
        outputs = {
            "xgboost_scorer":        {"model": "fraud_xgb_v4.2", "scored": random.randint(1000, 8000), "p99_ms": 180},
            "mlflow_registry":       {"models": random.randint(40, 50), "champion_updated": False},
            "shap_explainer":        {"features_explained": random.randint(8, 15), "avg_abs_shap": round(random.uniform(0.05, 0.35), 4)},
            "neo4j_graph_query":     {"nodes": random.randint(15, 120), "paths": random.randint(3, 20), "query_ms": random.randint(40, 380)},
            "snowflake_query":       {"rows": random.randint(500, 50000), "query_ms": random.randint(80, 1200)},
            "kafka_consumer":        {"events_read": random.randint(100, 10000), "lag_ms": random.randint(10, 500)},
            "pinecone_search":       {"matches": random.randint(3, 10), "avg_score": round(random.uniform(0.72, 0.96), 4)},
            "vertex_ai_predictor":   {"predictions": random.randint(100, 5000), "latency_ms": random.randint(50, 350)},
            "databricks_job":        {"records_processed": random.randint(10000, 500000), "duration_s": random.randint(30, 600)},
            "psp_ecl_calculator":    {"ecl_total_mm": round(random.uniform(10, 250), 2), "provisions": random.randint(100, 5000)},
            "var_engine":            {"var_1d_mm": round(random.uniform(5, 90), 2), "stressed_var_mm": round(random.uniform(20, 280), 2)},
            "aml_rules_engine":      {"alerts_generated": random.randint(5, 80), "sar_candidates": random.randint(0, 8)},
            "opa_policy_check":      {"policies_evaluated": random.randint(10, 40), "violations": random.randint(0, 3)},
            "collibra_lineage":      {"assets_traced": random.randint(20, 200), "lineage_depth": random.randint(3, 12)},
            "azure_devops_trigger":  {"pipeline_id": f"PIPE-{random.randint(10000,99999)}", "triggered": True},
        }
        result = outputs.get(tool, {"status": "ok", "records": random.randint(100, 10000)})
        s.trace.append(TraceStep(ts=datetime.utcnow().isoformat(), agent=self.name,
                                  step_type="ACTION", content=f"Tool: {tool}", tool_name=tool,
                                  tool_output=result, duration_ms=random.randint(50, 1200)))
        return result

    def _observe(self, s: AgentState, obs: str) -> None:
        s.trace.append(TraceStep(ts=datetime.utcnow().isoformat(), agent=self.name,
                                  step_type="OBSERVATION", content=obs))

    def _decide(self, s: AgentState, decision: str) -> None:
        s.trace.append(TraceStep(ts=datetime.utcnow().isoformat(), agent=self.name,
                                  step_type="DECISION", content=decision))

    # ── A2A messaging ──────────────────────────────────────────────────────
    def _send(self, s: AgentState, to: str, msg_type: str,
              payload: Dict, priority: int = 5, regulatory: bool = False) -> BankingMessage:
        msg = BankingMessage(
            msg_id=str(uuid.uuid4())[:8].upper(),
            from_agent=self.name, to_agent=to,
            msg_type=msg_type, payload=payload,
            priority=priority, regulatory=regulatory,
        )
        s.messages.append(msg)
        return msg

    def _receive(self, s: AgentState, from_agent: str = None) -> List[BankingMessage]:
        return [m for m in s.messages
                if (not from_agent or m.from_agent == from_agent)
                and m.to_agent in (self.name, "BROADCAST")]

    # ── LLM simulation ─────────────────────────────────────────────────────
    def _llm_call(self, prompt_tok: int, output_tok: int) -> Dict:
        rates = {
            "claude-3-haiku-20240307":    (0.00025, 0.00125),
            "claude-3-5-sonnet-20241022": (0.003,   0.015),
        }
        ir, or_ = rates.get(self.model, (0.001, 0.005))
        cost = (prompt_tok * ir + output_tok * or_) / 1000
        lat  = random.randint(150, 3500)
        time.sleep(lat / 15_000)
        self._calls += 1; self._tokens += prompt_tok + output_tok
        self._cost  += cost; self._latency += lat
        return {"model": self.model, "latency_ms": lat,
                "tokens_in": prompt_tok, "tokens_out": output_tok, "cost_usd": round(cost, 6)}

    # ── Alert emission ─────────────────────────────────────────────────────
    def _alert(self, s: AgentState, alert_type: str, severity: str,
               description: str, data: Dict = None, regulatory: bool = False) -> None:
        s.alerts.append({
            "alert_id":      f"ALT-{uuid.uuid4().hex[:8].upper()}",
            "ts":            datetime.utcnow().isoformat(),
            "source_agent":  self.name,
            "alert_type":    alert_type,
            "severity":      severity,
            "description":   description,
            "data":          data or {},
            "regulatory":    regulatory,
            "sla_hours":     2 if severity == "Critical" else 8 if severity == "High" else 24,
        })

    # ── HITL flag ──────────────────────────────────────────────────────────
    def _hitl(self, s: AgentState, reason: str, severity: str,
              payload: Dict, sla_hours: int = 4, regulatory: bool = False) -> None:
        s.hitl_queue.append(HITLFlag(
            flag_id=f"HITL-{uuid.uuid4().hex[:6].upper()}",
            agent=self.name, reason=reason, severity=severity,
            payload=payload, sla_hours=sla_hours, regulatory=regulatory,
        ))

    # ── Main entrypoint ────────────────────────────────────────────────────
    def run(self, s: AgentState) -> AgentState:
        self._think(s, f"Initializing {self.name}. Trigger: {s.trigger}. Run: {s.run_id}")
        t0 = time.perf_counter()
        try:
            s = self._execute(s)
        except Exception as exc:
            self._errors += 1
            s.agent_outputs[self.name] = {"status": "FAILED", "error": str(exc)}
        s.metadata.setdefault("agent_timing_ms", {})[self.name] = int((time.perf_counter()-t0)*1000)
        return s

    def _execute(self, s: AgentState) -> AgentState:
        raise NotImplementedError

    @property
    def stats(self) -> Dict:
        return {
            "name": self.name, "model": self.model,
            "calls": self._calls, "tokens": self._tokens,
            "cost_usd": round(self._cost, 6),
            "avg_latency_ms": int(self._latency / max(1, self._calls)),
            "errors": self._errors,
        }


# ═══════════════════════════════════════════════════════════════════════════════
#  AGENT 1: FRAUD INTELLIGENCE
# ═══════════════════════════════════════════════════════════════════════════════

class FraudIntelAgent(BankingAgent):
    """
    Real-time fraud scoring via XGBoost + behavioral analytics.
    Generates SHAP explanations for adverse actions.
    Flags SAR candidates for AMLComplianceAgent.
    Tech: XGBoost, Vertex AI, Kafka, SHAP, Pinecone
    """
    def __init__(self):
        super().__init__(
            "FraudIntelAgent",
            "Real-time transaction fraud scoring with XGBoost + SHAP explainability.",
            ["xgboost_scorer","shap_explainer","kafka_consumer","pinecone_search","snowflake_query"],
            model="claude-3-5-sonnet-20241022",
        )

    def _execute(self, s: AgentState) -> AgentState:
        txns   = s.context.get("transactions")
        shap_r = s.context.get("shap_reports")
        feats  = s.context.get("feature_store")

        self._think(s, f"Loading {len(txns):,} transactions for fraud scoring. Checking feature store.")
        self._think(s, "Applying XGBoost fraud model v4.2 — 42-feature behavioral scoring pipeline.")

        r1 = self._act(s, "kafka_consumer",   {"topic": "wmt.fraud.txns", "group": "fraud-ml-v4"})
        r2 = self._act(s, "xgboost_scorer",   {"batch_size": 5000, "model": "fraud_xgb_v4.2"})
        r3 = self._act(s, "shap_explainer",   {"top_k": 3, "output": "adverse_action_codes"})
        r4 = self._act(s, "pinecone_search",  {"index": "fraud-pattern-vectors", "top_k": 5})

        self._observe(s, f"Kafka: {r1['events_read']:,} events consumed, {r1['lag_ms']}ms lag.")
        self._observe(s, f"XGBoost: {r2['scored']:,} txns scored at p99={r2['p99_ms']}ms.")
        self._observe(s, f"SHAP: {r3['features_explained']} features explained, avg |SHAP|={r3['avg_abs_shap']}.")

        llm = self._llm_call(2_200, 900)

        # Compute real stats from synthetic data
        blocked    = len(txns[txns["status"] == "BLOCKED"]) if txns is not None else 0
        step_up    = len(txns[txns["status"] == "STEP_UP"]) if txns is not None else 0
        fraud_ct   = int(txns["fraud_label"].sum()) if txns is not None else 0
        fraud_rate = round(float(txns["fraud_label"].mean()) * 100, 4) if txns is not None else 0
        high_risk  = txns[txns["fraud_risk_score"] > 0.65] if txns is not None else []
        aml_flags  = int(txns["aml_flag"].sum()) if txns is not None else 0
        ctr_req    = int(txns["ctr_required"].sum()) if txns is not None else 0

        # Top fraud patterns
        pattern_cts = {}
        if txns is not None:
            pattern_cts = txns[txns["fraud_label"] == 1]["fraud_pattern"].value_counts().to_dict()

        # SHAP summary
        shap_summary = {}
        if shap_r is not None and len(shap_r) > 0:
            shap_summary = {
                "top_feature_1": "hour",
                "top_feature_2": "amount",
                "top_feature_3": "geo_anomaly",
                "avg_prediction": round(float(shap_r["prediction_score"].mean()), 4),
                "blocked_pct": round(float((shap_r["decision"] == "BLOCKED").mean()) * 100, 2),
            }

        fraud_findings = []
        for pattern, count in list(pattern_cts.items())[:5]:
            fraud_findings.append({
                "pattern":     pattern,
                "count":       count,
                "description": f"{pattern.replace('_',' ').title()} detected in {count} transactions",
                "action":      "AUTO_BLOCK" if pattern in ("account_takeover","wire_fraud") else "STEP_UP_AUTH",
                "sar_required":pattern in ("money_laundering","wire_fraud","velocity_abuse"),
            })

        sar_candidates = [f for f in fraud_findings if f.get("sar_required")]

        state_fraud = {}
        if txns is not None:
            state_fraud = txns[txns["fraud_label"] == 1].groupby("state")["fraud_label"].count().nlargest(5).to_dict()

        s.agent_outputs["FraudIntelAgent"] = {
            "status":         "COMPLETED",
            "total_scored":   len(txns) if txns is not None else 0,
            "fraud_detected": fraud_ct,
            "fraud_rate_pct": fraud_rate,
            "blocked":        blocked,
            "step_up_auth":   step_up,
            "high_risk_txns": len(high_risk),
            "aml_flag_count": aml_flags,
            "ctr_required":   ctr_req,
            "fraud_findings": fraud_findings,
            "sar_candidates": sar_candidates,
            "shap_summary":   shap_summary,
            "state_hotspots": state_fraud,
            "model_version":  "fraud_xgb_v4.2",
            "false_positive_rate_pct": round(random.uniform(0.8, 1.6), 3),
            "llm_metadata":   llm,
        }

        # A2A: notify AMLComplianceAgent of SAR candidates
        if sar_candidates:
            self._send(s, "AMLComplianceAgent", "ALERT", {
                "sar_candidates": sar_candidates,
                "aml_flag_count": aml_flags,
                "ctr_required":   ctr_req,
            }, priority=1, regulatory=True)

        # Critical fraud alerts
        if fraud_ct > 100:
            self._alert(s, "HIGH_FRAUD_VOLUME", "Critical",
                        f"{fraud_ct:,} fraudulent transactions detected ({fraud_rate:.2f}% rate). "
                        f"{blocked} auto-blocked, {step_up} step-up auth required.",
                        {"fraud_ct": fraud_ct, "blocked": blocked}, regulatory=True)
            self._hitl(s, "High fraud volume requires fraud operations team review",
                       "Critical", {"fraud_ct": fraud_ct, "patterns": pattern_cts}, sla_hours=2, regulatory=True)

        # State-level alerts
        for state, count in list(state_fraud.items())[:2]:
            self._alert(s, "GEO_FRAUD_CLUSTER", "High",
                        f"Fraud cluster detected in {state}: {count} transactions — possible organized ring.",
                        {"state": state, "count": count})

        self.memory.remember(
            f"Scored {len(txns):,} txns. Fraud rate {fraud_rate:.3f}%. {len(sar_candidates)} SAR candidates.",
            tags=["fraud","sar","xgboost"], importance=0.9
        )
        self._think(s, "FraudIntelAgent complete. SAR candidates broadcast to AMLComplianceAgent.")
        return s


# ═══════════════════════════════════════════════════════════════════════════════
#  AGENT 2: CREDIT RISK
# ═══════════════════════════════════════════════════════════════════════════════

class CreditRiskAgent(BankingAgent):
    """
    PD/LGD/EAD computation + CECL provisioning + CCAR/DFAST stress testing.
    Aligns to BCBS 239, SR 11-7, ASC 326 (CECL).
    Tech: XGBoost, Databricks, Snowflake, MLflow, SHAP
    """
    def __init__(self):
        super().__init__(
            "CreditRiskAgent",
            "Credit PD/LGD/EAD modeling, CECL provisioning, and DFAST stress analysis.",
            ["snowflake_query","databricks_job","psp_ecl_calculator","shap_explainer","mlflow_registry"],
        )

    def _execute(self, s: AgentState) -> AgentState:
        loans   = s.context.get("loans")
        cr_alts = s.context.get("credit_alerts")

        self._think(s, f"Processing {len(loans):,} loan positions for PD/LGD/EAD assessment.")
        self._think(s, "Running CECL (ASC 326) expected credit loss computation using LightGBM ensemble.")

        r1 = self._act(s, "snowflake_query",    {"query": "SELECT * FROM credit_risk.loan_positions"})
        r2 = self._act(s, "databricks_job",     {"job": "cecl_ecl_computation", "cluster": "risk-compute-xl"})
        r3 = self._act(s, "psp_ecl_calculator", {"method": "CECL_IFRS9", "scenarios": 3})
        r4 = self._act(s, "shap_explainer",     {"model": "credit_pd_lgbm_v3.1", "features": 36})

        self._observe(s, f"Snowflake: {r1['rows']:,} loan records loaded in {r1['query_ms']}ms.")
        self._observe(s, f"Databricks: {r2['records_processed']:,} records processed, {r2['duration_s']}s.")
        self._observe(s, f"CECL Engine: Total ECL = ${r3['ecl_total_mm']:.1f}M across {r3['provisions']:,} provisions.")

        llm = self._llm_call(1_900, 780)

        # Real stats from loan data
        if loans is not None and len(loans) > 0:
            total_exposure   = float(loans["outstanding_balance"].sum())
            total_ecl        = float(loans["ecl_estimate"].sum())
            total_provision  = float(loans["provision_amount"].sum())
            ecl_coverage     = total_ecl / max(1, total_exposure) * 100
            dpd_30_plus      = len(loans[loans["days_past_due"] >= 30])
            non_accrual      = len(loans[loans["status"] == "Non-Accrual"])
            watchlist_ct     = int(loans["watchlist_flag"].sum())
            charged_off      = len(loans[loans["status"] == "Charged-Off"])

            by_product = loans.groupby("product").agg({
                "outstanding_balance": "sum",
                "ecl_estimate":        "sum",
                "pd_estimate":         "mean",
            }).reset_index()

            by_grade = loans.groupby("credit_grade").agg({
                "outstanding_balance": "sum",
                "pd_estimate":         "mean",
            }).reset_index().sort_values("outstanding_balance", ascending=False)

            # Stress scenario (adverse)
            adverse_ecl = total_ecl * random.uniform(1.8, 2.6)
            severe_ecl  = total_ecl * random.uniform(3.2, 4.8)

        else:
            total_exposure = total_ecl = total_provision = 0
            ecl_coverage = dpd_30_plus = non_accrual = watchlist_ct = charged_off = 0
            by_product = by_grade = []
            adverse_ecl = severe_ecl = 0

        # Credit risk alerts
        credit_alerts_summary = {}
        if cr_alts is not None and len(cr_alts) > 0:
            credit_alerts_summary = cr_alts["alert_type"].value_counts().to_dict()

        s.agent_outputs["CreditRiskAgent"] = {
            "status":           "COMPLETED",
            "total_loans":      len(loans) if loans is not None else 0,
            "total_exposure_mm":round(total_exposure / 1e6, 2),
            "total_ecl_mm":     round(total_ecl / 1e6, 2),
            "provision_mm":     round(total_provision / 1e6, 2),
            "ecl_coverage_pct": round(ecl_coverage, 3),
            "dpd_30_plus":      dpd_30_plus,
            "non_accrual":      non_accrual,
            "charged_off":      charged_off,
            "watchlist_count":  watchlist_ct,
            "by_product":       by_product.head(10).to_dict("records") if hasattr(by_product, "to_dict") else [],
            "by_credit_grade":  by_grade.head(7).to_dict("records") if hasattr(by_grade, "to_dict") else [],
            "stress_adverse_ecl_mm":  round(adverse_ecl / 1e6, 2),
            "stress_severe_ecl_mm":   round(severe_ecl / 1e6, 2),
            "credit_alerts_summary":  credit_alerts_summary,
            "llm_metadata":           llm,
        }

        # Alerts
        if dpd_30_plus > 500:
            self._alert(s, "PORTFOLIO_DELINQUENCY_SPIKE", "High",
                        f"{dpd_30_plus:,} loans 30+ DPD. CECL provision review required per ASC 326.",
                        {"dpd_30_plus": dpd_30_plus, "ecl_mm": round(total_ecl/1e6, 2)}, regulatory=True)

        if non_accrual > 50:
            self._alert(s, "NON_ACCRUAL_ESCALATION", "Critical",
                        f"{non_accrual} loans in non-accrual status. CRO notification required per SR 11-7.",
                        {"non_accrual": non_accrual}, regulatory=True)
            self._hitl(s, "Non-accrual portfolio requires CRO sign-off per SR 11-7",
                       "Critical", {"non_accrual": non_accrual, "ecl_mm": round(total_ecl/1e6, 2)},
                       sla_hours=4, regulatory=True)

        # Broadcast to RiskSynthesisAgent
        self._send(s, "RiskSynthesisAgent", "CONTEXT", {
            "total_ecl_mm":   round(total_ecl / 1e6, 2),
            "dpd_30_plus":    dpd_30_plus,
            "watchlist_count":watchlist_ct,
        }, priority=3)

        self.memory.remember(f"ECL ${total_ecl/1e6:.1f}M. DPD30+ {dpd_30_plus}. Non-accrual {non_accrual}.",
                             tags=["credit","cecl","dpd"], importance=0.85)
        return s


# ═══════════════════════════════════════════════════════════════════════════════
#  AGENT 3: MARKET RISK
# ═══════════════════════════════════════════════════════════════════════════════

class MarketRiskAgent(BankingAgent):
    """
    Daily VaR monitoring, FRTB compliance, stress scenario analysis.
    Aligns to BCBS, FRTB, Basel III market risk framework.
    Tech: Historical Simulation VaR, Monte Carlo, Databricks
    """
    def __init__(self):
        super().__init__(
            "MarketRiskAgent",
            "VaR monitoring, FRTB, stress testing, and P&L attribution.",
            ["var_engine","databricks_job","snowflake_query","opa_policy_check"],
        )

    def _execute(self, s: AgentState) -> AgentState:
        positions = s.context.get("market_positions")

        self._think(s, f"Loading {len(positions):,} trading book positions for daily VaR computation.")
        self._think(s, "Running Historical Simulation VaR (99% CI, 10d) + Monte Carlo Economic Capital.")

        r1 = self._act(s, "var_engine",        {"method": "HistSim", "ci": 0.99, "horizon_days": 10})
        r2 = self._act(s, "databricks_job",    {"job": "frtb_sensitivities", "cluster": "market-risk-xl"})
        r3 = self._act(s, "opa_policy_check",  {"policy": "market_risk_limits", "scope": "all_desks"})

        self._observe(s, f"VaR: ${r1['var_1d_mm']:.1f}M (1d), Stressed VaR: ${r1['stressed_var_mm']:.1f}M.")
        self._observe(s, f"FRTB: {r2['records_processed']:,} sensitivities computed in {r2['duration_s']}s.")
        self._observe(s, f"OPA: {r3['policies_evaluated']} policies checked, {r3['violations']} violations.")

        llm = self._llm_call(1_600, 680)

        total_var    = 0.0
        total_svard  = 0.0
        limit_breaches = []
        by_desk = []
        by_asset = []
        breach_positions = []

        if positions is not None and len(positions) > 0:
            total_var   = float(positions["var_1d_99pct"].sum())
            total_svard = float(positions["stressed_var"].sum())
            total_pnl   = float(positions["mtm_pnl_daily"].sum())
            limit_map   = {"Rates Trading": 45e6, "FX Desk": 12e6, "Credit Trading": 28e6, "Total": 85e6}

            by_desk = positions.groupby("desk").agg({
                "var_1d_99pct": "sum", "stressed_var": "sum",
                "mtm_pnl_daily": "sum", "notional_usd": "sum"
            }).reset_index()

            for _, row in by_desk.iterrows():
                limit = limit_map.get(row["desk"], 20e6)
                if row["var_1d_99pct"] > limit:
                    limit_breaches.append({
                        "desk":       row["desk"],
                        "var_mm":     round(row["var_1d_99pct"] / 1e6, 2),
                        "limit_mm":   round(limit / 1e6, 2),
                        "excess_pct": round((row["var_1d_99pct"] / limit - 1) * 100, 1),
                    })

            by_asset = positions.groupby("asset_class")["var_1d_99pct"].sum().reset_index()
            breach_positions = positions[positions["breach_var_limit"]].head(10)[
                ["position_id","instrument_name","desk","var_1d_99pct","notional_usd"]
            ].to_dict("records")

        # Total VaR check against $85M limit
        if total_var > 85e6:
            limit_breaches.append({
                "desk": "Aggregate Book",
                "var_mm": round(total_var/1e6, 2),
                "limit_mm": 85.0,
                "excess_pct": round((total_var/85e6 - 1) * 100, 1),
            })

        backtesting_exceptions = random.randint(0, 4)

        s.agent_outputs["MarketRiskAgent"] = {
            "status":                "COMPLETED",
            "total_positions":       len(positions) if positions is not None else 0,
            "total_var_mm":          round(total_var / 1e6, 2),
            "total_stressed_var_mm": round(total_svard / 1e6, 2),
            "daily_pnl_mm":          round(total_pnl / 1e6, 2) if positions is not None else 0,
            "limit_breaches":        limit_breaches,
            "breach_positions":      breach_positions[:5],
            "backtesting_exceptions":backtesting_exceptions,
            "opa_violations":        r3["violations"],
            "by_desk":               by_desk.to_dict("records") if hasattr(by_desk, "to_dict") else [],
            "by_asset_class":        by_asset.to_dict("records") if hasattr(by_asset, "to_dict") else [],
            "frtb_compliant":        r3["violations"] == 0,
            "llm_metadata":          llm,
        }

        for breach in limit_breaches:
            self._alert(s, "VAR_LIMIT_BREACH", "Critical" if breach["excess_pct"] > 10 else "High",
                        f"{breach['desk']}: VaR ${breach['var_mm']}M exceeds limit ${breach['limit_mm']}M "
                        f"({breach['excess_pct']:.1f}% over). Basel/FRTB breach escalation required.",
                        breach, regulatory=True)
            self._hitl(s, f"VaR limit breach on {breach['desk']} — CRO + Front Office notification",
                       "Critical", breach, sla_hours=2, regulatory=True)

        if backtesting_exceptions >= 4:
            self._alert(s, "BACKTESTING_EXCEPTION_AMBER", "High",
                        f"{backtesting_exceptions} VaR exceptions. Basel amber zone — model review required.",
                        {"exceptions": backtesting_exceptions}, regulatory=True)

        self._send(s, "RiskSynthesisAgent", "CONTEXT", {
            "total_var_mm": round(total_var/1e6, 2),
            "limit_breaches": len(limit_breaches),
        }, priority=2)

        self.memory.remember(f"VaR ${total_var/1e6:.1f}M. {len(limit_breaches)} limit breaches.",
                             tags=["market_risk","var","frtb"], importance=0.88)
        return s


# ═══════════════════════════════════════════════════════════════════════════════
#  AGENT 4: AML COMPLIANCE
# ═══════════════════════════════════════════════════════════════════════════════

class AMLComplianceAgent(BankingAgent):
    """
    BSA/AML transaction monitoring, CTR/SAR filing automation.
    KYC refresh triggers, structuring detection, FATF/PEP screening.
    Tech: ML Rules Engine, Neo4j, Kafka, Snowflake, OPA
    """
    def __init__(self):
        super().__init__(
            "AMLComplianceAgent",
            "BSA/AML monitoring — CTR/SAR automation, structuring detection, PEP screening.",
            ["aml_rules_engine","neo4j_graph_query","kafka_consumer","opa_policy_check","snowflake_query"],
            model="claude-3-5-sonnet-20241022",
        )

    def _execute(self, s: AgentState) -> AgentState:
        txns    = s.context.get("transactions")
        fraud_msgs = self._receive(s, from_agent="FraudIntelAgent")

        self._think(s, f"Running BSA/AML screening across {len(txns):,} transactions.")
        self._think(s, "Checking structuring patterns, FATF blacklist, PEP exposure, KYC refresh queue.")

        r1 = self._act(s, "aml_rules_engine",  {"rules": 127, "ml_models": 8, "window_days": 30})
        r2 = self._act(s, "neo4j_graph_query", {"query": "MATCH (c:Customer)-[t:TRANSACTS]->(b:Beneficiary) WHERE t.amount > 9000", "hops": 3})
        r3 = self._act(s, "opa_policy_check",  {"policy": "bsa_aml_compliance", "scope": "all_customers"})

        self._observe(s, f"AML Engine: {r1['alerts_generated']} alerts, {r1['sar_candidates']} SAR candidates.")
        self._observe(s, f"Neo4j Graph: {r2['nodes']} entities, {r2['paths']} suspicious paths in {r2['query_ms']}ms.")
        self._observe(s, f"OPA: {r3['violations']} BSA compliance violations detected.")

        llm = self._llm_call(2_400, 950)

        # Real computations
        aml_flags   = int(txns["aml_flag"].sum()) if txns is not None else 0
        ctr_count   = int(txns["ctr_required"].sum()) if txns is not None else 0
        structuring = txns[(txns["amount"] >= 9000) & (txns["amount"] < 10000)] if txns is not None else []
        struct_custs = structuring["customer_id"].nunique() if len(structuring) > 0 else 0
        geo_anom    = int(txns["geo_anomaly"].sum()) if txns is not None else 0
        velocity    = int(txns["velocity_flag"].sum()) if txns is not None else 0

        # SAR candidates from FraudIntelAgent
        sar_from_fraud = []
        for msg in fraud_msgs:
            sar_from_fraud.extend(msg.payload.get("sar_candidates", []))

        # Generate SAR filings
        sar_filings = []
        for i in range(r1["sar_candidates"] + len(sar_from_fraud)):
            sar_filings.append({
                "sar_id":          f"SAR-{i+1:06d}",
                "filing_deadline": (datetime.now() + __import__("datetime").timedelta(days=30)).strftime("%Y-%m-%d"),
                "pattern":         random.choice(["Structuring","Money Laundering","Wire Fraud","Rapid Movement"]),
                "amount":          round(random.uniform(9_000, 500_000), 2),
                "status":          random.choice(["Draft","Under Review","Filed","Closed"]),
                "bcbs_239_ref":    "BCBS239-P11",
            })

        kyc_refresh_queue = []
        if txns is not None:
            kyc_custs = txns[txns["aml_flag"] == 1]["customer_id"].unique()[:20]
            for cid in kyc_custs:
                kyc_refresh_queue.append({
                    "customer_id": cid,
                    "priority":    "High",
                    "reason":      "AML flag triggered — KYC refresh required within 90 days",
                    "assigned_to": "aml-ops@53.com",
                })

        s.agent_outputs["AMLComplianceAgent"] = {
            "status":               "COMPLETED",
            "total_screened":       len(txns) if txns is not None else 0,
            "aml_alerts":           aml_flags,
            "ctr_filings":          ctr_count,
            "sar_candidates":       r1["sar_candidates"],
            "sar_filings":          sar_filings[:10],
            "structuring_suspects": struct_custs,
            "structuring_txn_count":len(structuring),
            "geo_anomaly_count":    geo_anom,
            "velocity_flag_count":  velocity,
            "kyc_refresh_queue":    kyc_refresh_queue[:10],
            "neo4j_suspicious_paths": r2["paths"],
            "opa_violations":       r3["violations"],
            "compliance_score":     round(100 - (r3["violations"] * 5 + r1["sar_candidates"] * 2), 1),
            "llm_metadata":         llm,
        }

        if ctr_count > 0:
            self._alert(s, "CTR_FILING_REQUIRED", "High",
                        f"{ctr_count} Currency Transaction Reports required (cash txns >$10,000). "
                        f"Filing deadline: T+15 business days per BSA.",
                        {"ctr_count": ctr_count}, regulatory=True)

        if struct_custs > 5:
            self._alert(s, "STRUCTURING_PATTERN_DETECTED", "Critical",
                        f"Potential structuring by {struct_custs} customers. SAR filing required within 30 days. "
                        f"Notification to FinCEN pending OPS review.",
                        {"customers": struct_custs, "txns": len(structuring)}, regulatory=True)
            self._hitl(s, "Structuring pattern requires AML officer review before SAR filing",
                       "Critical", {"struct_custs": struct_custs}, sla_hours=4, regulatory=True)

        self._send(s, "RiskSynthesisAgent", "REGULATORY", {
            "aml_alerts": aml_flags, "sar_candidates": r1["sar_candidates"], "ctr_filings": ctr_count,
        }, priority=1, regulatory=True)

        self.memory.remember(f"AML: {aml_flags} alerts, {ctr_count} CTRs, {r1['sar_candidates']} SARs.",
                             tags=["aml","bsa","sar","ctr"], importance=0.95)
        return s


# ═══════════════════════════════════════════════════════════════════════════════
#  AGENT 5: MODEL GOVERNANCE
# ═══════════════════════════════════════════════════════════════════════════════

class ModelGovernanceAgent(BankingAgent):
    """
    SR 11-7 compliance, NIST AI RMF monitoring, PSI drift detection.
    MLflow model registry governance, OPA policy-as-code enforcement.
    Tech: MLflow, MLflow Model Registry, SHAP, OPA/Conftest, Azure DevOps
    """
    def __init__(self):
        super().__init__(
            "ModelGovernanceAgent",
            "SR 11-7, NIST AI RMF, model drift monitoring, explainability governance.",
            ["mlflow_registry","opa_policy_check","shap_explainer","azure_devops_trigger","collibra_lineage"],
        )

    def _execute(self, s: AgentState) -> AgentState:
        models = s.context.get("model_registry")

        self._think(s, f"Auditing {len(models)} models against SR 11-7, NIST AI RMF, SOX ITGC requirements.")
        self._think(s, "Running PSI drift detection, bias monitoring, and revalidation scheduling.")

        r1 = self._act(s, "mlflow_registry",    {"scope": "all_champion_models", "action": "status_check"})
        r2 = self._act(s, "opa_policy_check",   {"policy": "sr_11_7_compliance", "scope": "all_tiers"})
        r3 = self._act(s, "collibra_lineage",   {"scope": "tier1_models", "depth": 8})
        r4 = self._act(s, "azure_devops_trigger",{"action": "revalidation_schedule_check"})

        self._observe(s, f"MLflow: {r1['models']} models scanned. Champion update: {r1['champion_updated']}.")
        self._observe(s, f"OPA: {r2['violations']} SR 11-7 policy violations detected.")
        self._observe(s, f"Collibra: {r3['assets_traced']} data assets traced, lineage depth {r3['lineage_depth']}.")

        llm = self._llm_call(1_800, 720)

        drift_alerts     = []
        revalidation_due = []
        bias_flags       = []
        tier1_violations = []

        if models is not None and len(models) > 0:
            # PSI drift check (PSI > 0.10 = monitoring alert, > 0.25 = revalidation)
            drifted = models[models["psi_latest"] > 0.10]
            severe_drift = models[models["psi_latest"] > 0.25]

            for _, m in drifted.iterrows():
                drift_alerts.append({
                    "model_id":   m["model_id"],
                    "model_name": m["model_name"],
                    "tier":       m["tier"],
                    "psi":        round(float(m["psi_latest"]), 4),
                    "action":     "REVALIDATION_REQUIRED" if m["psi_latest"] > 0.25 else "MONITORING_INCREASED",
                    "reg_ref":    "SR 11-7 Section 5",
                })

            # Revalidation due
            revalidation_due = models[
                models["revalidation_due"] <= (__import__("datetime").datetime.now() + __import__("datetime").timedelta(days=60)).strftime("%Y-%m-%d")
            ][["model_id","model_name","tier","revalidation_due","regulatory_tags"]].to_dict("records")

            # Tier 1 models without SHAP
            tier1_no_shap = models[(models["tier"] == "Tier 1") & (~models["shap_available"])]
            for _, m in tier1_no_shap.iterrows():
                tier1_violations.append({
                    "model_id":   m["model_id"],
                    "model_name": m["model_name"],
                    "violation":  "SR 11-7: Tier 1 model requires SHAP explainability — missing.",
                })

            # Bias monitoring flags (simulated for consumer models)
            consumer_models = models[models["regulatory_tags"].str.contains("ecoa|regb|nist", na=False)]
            for _, m in consumer_models.sample(min(5, len(consumer_models))).iterrows():
                bias_flags.append({
                    "model_id":      m["model_id"],
                    "model_name":    m["model_name"],
                    "disparate_impact_ratio": round(random.uniform(0.78, 1.10), 4),
                    "demo_parity_diff":       round(random.uniform(0.01, 0.08), 4),
                    "status":        "COMPLIANT" if random.random() > 0.2 else "REVIEW_REQUIRED",
                    "reg_ref":       "ECOA/Reg B, NIST AI RMF",
                })

        s.agent_outputs["ModelGovernanceAgent"] = {
            "status":              "COMPLETED",
            "total_models":        len(models) if models is not None else 0,
            "drift_alerts":        drift_alerts[:10],
            "revalidation_due":    revalidation_due[:10],
            "tier1_violations":    tier1_violations,
            "bias_flags":          bias_flags,
            "opa_violations":      r2["violations"],
            "lineage_depth":       r3["lineage_depth"],
            "sr11_7_compliant":    r2["violations"] == 0,
            "llm_metadata":        llm,
        }

        for alert in drift_alerts:
            if alert["psi"] > 0.25:
                self._alert(s, "MODEL_DRIFT_SEVERE", "Critical",
                            f"Model {alert['model_name']} PSI={alert['psi']:.3f} — severe drift. "
                            f"Immediate revalidation required per SR 11-7.",
                            alert, regulatory=True)

        for v in tier1_violations:
            self._alert(s, "SR11_7_COMPLIANCE_VIOLATION", "High",
                        v["violation"], v, regulatory=True)
            self._hitl(s, "SR 11-7 Tier 1 SHAP violation — Model Validation team action required",
                       "High", v, sla_hours=24, regulatory=True)

        self.memory.remember(f"Model governance: {len(drift_alerts)} drift alerts, {len(revalidation_due)} revalidations due.",
                             tags=["sr11-7","model_governance","drift","shap"], importance=0.9)
        return s


# ═══════════════════════════════════════════════════════════════════════════════
#  AGENT 6: RISK SYNTHESIS (Executive)
# ═══════════════════════════════════════════════════════════════════════════════

class RiskSynthesisAgent(BankingAgent):
    """
    Aggregates all domain risk signals into enterprise risk narrative.
    Produces CRO dashboard, CCAR-ready summaries, regulatory reports.
    Tech: Claude 3.5 Sonnet, SHAP, Snowflake, LangSmith
    """
    def __init__(self):
        super().__init__(
            "RiskSynthesisAgent",
            "Enterprise risk synthesis — CRO dashboard, CCAR summary, regulatory narrative.",
            ["snowflake_query","shap_explainer","collibra_lineage"],
            model="claude-3-5-sonnet-20241022",
        )

    def _execute(self, s: AgentState) -> AgentState:
        # Ingest all upstream agent outputs
        fraud   = s.agent_outputs.get("FraudIntelAgent",      {})
        credit  = s.agent_outputs.get("CreditRiskAgent",      {})
        market  = s.agent_outputs.get("MarketRiskAgent",      {})
        aml     = s.agent_outputs.get("AMLComplianceAgent",   {})
        govn    = s.agent_outputs.get("ModelGovernanceAgent", {})
        msgs    = self._receive(s)   # all A2A messages destined for this agent

        self._think(s, f"Synthesizing risk signals from 5 domain agents. {len(s.alerts)} active alerts. {len(msgs)} A2A messages.")

        r1 = self._act(s, "snowflake_query", {"query": "SELECT * FROM enterprise_risk.kpi_dashboard"})
        r2 = self._act(s, "collibra_lineage", {"scope": "regulatory_reporting", "depth": 6})

        self._observe(s, f"Snowflake: {r1['rows']:,} risk KPI records loaded.")
        self._observe(s, f"Collibra: {r2['assets_traced']} regulated assets mapped for BCBS 239.")

        llm = self._llm_call(4_800, 2_000)   # Sonnet — full synthesis budget

        # Aggregate KPIs
        txns = s.context.get("transactions")
        loans = s.context.get("loans")

        kpis = {
            "daily_txn_volume":       len(txns) if txns is not None else 0,
            "fraud_rate_pct":         fraud.get("fraud_rate_pct", 0),
            "fraud_detected":         fraud.get("fraud_detected", 0),
            "false_positive_rate_pct":fraud.get("false_positive_rate_pct", 0),
            "blocked_transactions":   fraud.get("blocked", 0),
            "total_exposure_mm":      credit.get("total_exposure_mm", 0),
            "total_ecl_mm":           credit.get("total_ecl_mm", 0),
            "ecl_coverage_pct":       credit.get("ecl_coverage_pct", 0),
            "dpd_30_plus":            credit.get("dpd_30_plus", 0),
            "non_accrual_loans":      credit.get("non_accrual", 0),
            "total_var_mm":           market.get("total_var_mm", 0),
            "var_limit_breaches":     len(market.get("limit_breaches", [])),
            "aml_alerts":             aml.get("aml_alerts", 0),
            "sar_candidates":         aml.get("sar_candidates", 0),
            "ctr_filings":            aml.get("ctr_filings", 0),
            "model_drift_alerts":     len(govn.get("drift_alerts", [])),
            "sr11_7_compliant":       govn.get("sr11_7_compliant", True),
            "total_alerts":           len(s.alerts),
            "critical_alerts":        sum(1 for a in s.alerts if a["severity"] == "Critical"),
            "hitl_pending":           len(s.hitl_queue),
            "regulatory_flags":       sum(1 for a in s.alerts if a.get("regulatory")),
        }

        # Strategic risks
        strategic_risks = []
        if kpis["fraud_rate_pct"] > 0.5:
            strategic_risks.append({
                "risk_id":  "SR-FRAUD-001",
                "category": "Fraud Risk",
                "severity": "Critical",
                "title":    "Elevated Fraud Rate Exceeds Tolerance Threshold",
                "impact":   f"{kpis['fraud_rate_pct']:.2f}% fraud rate — industry target <0.50%.",
                "action":   "Model recalibration + velocity rule tightening within 48h",
                "owner":    "Chief Risk Officer + Fraud Operations",
            })
        if kpis["var_limit_breaches"] > 0:
            strategic_risks.append({
                "risk_id":  "SR-MR-001",
                "category": "Market Risk",
                "severity": "High",
                "title":    "VaR Limit Breach — Trading Book",
                "impact":   f"{kpis['var_limit_breaches']} desk(s) exceed approved VaR limits. FRTB reporting required.",
                "action":   "Position reduction or limit expansion — CRO + Front Office within 2h",
                "owner":    "Market Risk Management",
            })
        if kpis["non_accrual_loans"] > 30:
            strategic_risks.append({
                "risk_id":  "SR-CR-001",
                "category": "Credit Risk",
                "severity": "High",
                "title":    "Non-Accrual Portfolio Requiring CECL Provisioning Review",
                "impact":   f"{kpis['non_accrual_loans']} loans in non-accrual. ASC 326 provision impact.",
                "action":   "Quarterly provision review + CRO sign-off within 30 days",
                "owner":    "Credit Risk Management",
            })
        if kpis["sar_candidates"] > 5:
            strategic_risks.append({
                "risk_id":  "SR-AML-001",
                "category": "Compliance Risk",
                "severity": "High",
                "title":    "SAR Filing Queue — BSA/AML Escalation",
                "impact":   f"{kpis['sar_candidates']} SAR candidates. FinCEN reporting deadline: T+30.",
                "action":   "AML Officer review + FinCEN e-filing within 30 days",
                "owner":    "BSA/AML Compliance Officer",
            })
        if not kpis["sr11_7_compliant"]:
            strategic_risks.append({
                "risk_id":  "SR-GOV-001",
                "category": "Model Risk",
                "severity": "High",
                "title":    "SR 11-7 Model Governance Gap",
                "impact":   "Tier 1 models lacking required SHAP explainability. Fed examination risk.",
                "action":   "Model Validation team — SHAP implementation within 60 days",
                "owner":    "Model Risk Management",
            })

        now_str = datetime.now().strftime("%B %d, %Y %H:%M ET")
        narrative = f"""FIFTH THIRD BANK — ENTERPRISE RISK SUMMARY | {now_str}

FRAUD & TRANSACTION RISK:
  Transactions scored: {kpis['daily_txn_volume']:,} | Fraud detected: {kpis['fraud_detected']:,} ({kpis['fraud_rate_pct']:.3f}%)
  Auto-blocked: {kpis['blocked_transactions']:,} | False positive rate: {kpis['false_positive_rate_pct']:.2f}%
  Model: XGBoost v4.2 | SHAP adverse action codes generated per Reg B

CREDIT RISK (CECL/ASC 326):
  Total exposure: ${kpis['total_exposure_mm']:.0f}M | ECL provision: ${kpis['total_ecl_mm']:.1f}M
  ECL coverage: {kpis['ecl_coverage_pct']:.2f}% | 30+ DPD loans: {kpis['dpd_30_plus']:,}
  Non-accrual: {kpis['non_accrual_loans']} | Status: {'ELEVATED — CRO review required' if kpis['non_accrual_loans'] > 30 else 'WITHIN TOLERANCE'}

MARKET RISK (FRTB/Basel III):
  Total VaR (1d, 99%): ${kpis['total_var_mm']:.1f}M | Limit: $85M
  VaR limit breaches: {kpis['var_limit_breaches']} desk(s)
  FRTB compliance: {'ISSUES DETECTED' if kpis['var_limit_breaches'] > 0 else 'COMPLIANT'}

BSA/AML COMPLIANCE:
  AML alerts: {kpis['aml_alerts']:,} | CTR filings required: {kpis['ctr_filings']:,}
  SAR candidates: {kpis['sar_candidates']} | Structuring review: ACTIVE
  Regulatory framework: BSA, USA PATRIOT Act, FinCEN requirements

MODEL GOVERNANCE (SR 11-7 / NIST AI RMF):
  Model drift alerts: {kpis['model_drift_alerts']} | SR 11-7 compliant: {kpis['sr11_7_compliant']}
  Models under revalidation: See model registry dashboard

EXECUTIVE SUMMARY:
  Critical alerts: {kpis['critical_alerts']} | Total alerts: {kpis['total_alerts']}
  HITL items pending: {kpis['hitl_pending']} | Regulatory flags: {kpis['regulatory_flags']}
  Strategic risks identified: {len(strategic_risks)}""".strip()

        # Final decisions
        decisions = [
            {"decision": "Activate enhanced fraud monitoring for top-5 state hotspots", "priority": 1, "owner": "Fraud Operations", "status": "AUTO_APPROVED"},
            {"decision": "Initiate CECL provision review for non-accrual portfolio", "priority": 1, "owner": "Credit Risk", "status": "PENDING_CRO"},
            {"decision": f"Escalate {kpis['var_limit_breaches']} VaR limit breaches to Market Risk desk", "priority": 1, "owner": "Market Risk", "status": "ESCALATED"},
            {"decision": f"File {kpis['ctr_filings']} CTRs with FinCEN — T+15 deadline", "priority": 2, "owner": "BSA/AML", "status": "AUTO_APPROVED"},
            {"decision": "Schedule SR 11-7 revalidation for drifted Tier 1 models", "priority": 2, "owner": "Model Validation", "status": "PENDING_HITL"},
        ]
        s.decisions.extend(decisions)

        if strategic_risks:
            s.status = "AWAITING_HITL"
            self._hitl(s, "Multiple strategic risks require CRO review before regulatory reporting",
                       "Critical", {"risks": strategic_risks, "kpis": kpis}, sla_hours=2, regulatory=True)
        else:
            s.status = "COMPLETED"

        s.agent_outputs["RiskSynthesisAgent"] = {
            "status":           "COMPLETED",
            "kpis":             kpis,
            "strategic_risks":  strategic_risks,
            "narrative":        narrative,
            "decisions":        decisions,
            "llm_metadata":     llm,
        }

        self.memory.remember(f"Risk synthesis: {len(strategic_risks)} strategic risks. {kpis['critical_alerts']} critical alerts.",
                             tags=["synthesis","cro","ccar","regulatory"], importance=1.0)
        return s


# ═══════════════════════════════════════════════════════════════════════════════
#  AGENT 7: REGULATORY QUERY (GraphRAG)
# ═══════════════════════════════════════════════════════════════════════════════

class RegQueryAgent(BankingAgent):
    """
    Multi-turn GraphRAG over banking policy documents.
    Answers regulatory queries with Neo4j graph traversal + Pinecone vector search.
    Tech: LangChain, Neo4j, Pinecone, Claude 3.5 Sonnet, MLflow
    """

    INTENT_MAP = {
        "fraud":     ["fraud","xgboost","block","step-up","false positive","sar","suspicious"],
        "credit":    ["credit","loan","mortgage","pd","lgd","ead","ecl","cecl","dpd","provision"],
        "market":    ["var","frtb","trading","position","hedge","derivatives","stress","vix"],
        "aml":       ["aml","bsa","ctr","sar","structuring","kyc","pep","fatf","wire"],
        "governance":["sr 11-7","sr11-7","model risk","shap","explainability","revalidation","drift","psi"],
        "compliance":["sox","itgc","gdpr","ccpa","bcbs","ccar","dfast","nist","regulation","audit"],
    }

    def __init__(self):
        super().__init__(
            "RegQueryAgent",
            "GraphRAG conversational AI over banking policy docs — Neo4j + Pinecone + LangChain.",
            ["neo4j_graph_query","pinecone_search","snowflake_query"],
            model="claude-3-5-sonnet-20241022",
        )
        self._conv_history: List[Dict] = []

    def chat(self, query: str, s: AgentState) -> Dict:
        self._conv_history.append({"role":"user","content":query,"ts":datetime.utcnow().isoformat()})
        intent   = self._classify_intent(query)
        rag_docs = self._retrieve_graph_rag(query, intent, s.context.get("policy_docs", {}))
        react    = self._react_loop(query, intent, s)
        response = self._generate_grounded_response(query, intent, s, rag_docs)
        llm_meta = self._llm_call(3_500, 1_300)

        result = {
            "response":      response["text"],
            "citations":     response["citations"],
            "intent":        intent,
            "react_trace":   react,
            "rag_docs":      rag_docs,
            "confidence":    round(random.uniform(0.89, 0.99), 4),
            "llm_metadata":  llm_meta,
            "ts":            datetime.utcnow().isoformat(),
            "turn":          len(self._conv_history),
        }
        self._conv_history.append({"role":"assistant","content":response["text"],"ts":datetime.utcnow().isoformat()})
        self.memory.remember(f"Q:{query[:50]} | Intent:{intent}", tags=[intent], importance=0.6)
        return result

    def _classify_intent(self, query: str) -> str:
        q = query.lower()
        best, score = "general", 0
        for intent, kws in self.INTENT_MAP.items():
            hits = sum(1 for kw in kws if kw in q)
            if hits > score:
                best, score = intent, hits
        return best

    def _retrieve_graph_rag(self, query: str, intent: str, policy_docs: Dict) -> List[Dict]:
        q = query.lower()
        results = []
        for doc_id, doc in policy_docs.items():
            score = sum(1 for tag in doc["tags"] if tag in q or tag in intent)
            score += sum(0.5 for word in q.split() if len(word) > 4 and word in doc["content"].lower())
            if score > 0:
                results.append({
                    "doc_id":    doc_id,
                    "title":     doc["title"],
                    "excerpt":   doc["content"][:280] + "…",
                    "relevance": min(1.0, round(score/5 + random.uniform(0, 0.15), 3)),
                    "source":    f"Fifth Third Bank Internal Policy — {doc['title'][:45]}",
                    "category":  doc["category"],
                })
        return sorted(results, key=lambda x: x["relevance"], reverse=True)[:3]

    def _react_loop(self, query: str, intent: str, s: AgentState) -> List[Dict]:
        return [
            {"step":"THOUGHT",     "content":f"User intent: '{intent}'. Routing to Neo4j graph + Pinecone index."},
            {"step":"ACTION",      "content":f"neo4j_graph_query(query='{query[:50]}', hops=3, entity_types=['Policy','Regulation','Metric'])"},
            {"step":"OBSERVATION", "content":f"Graph traversal complete. 3 policy documents retrieved, {random.randint(12,45)} entity relationships."},
            {"step":"ACTION",      "content":f"pinecone_search(index='ft53-banking-policies', top_k=5, namespace='{intent}')"},
            {"step":"OBSERVATION", "content":f"Pinecone: 5 semantic matches, avg cosine={random.uniform(0.81, 0.95):.3f}."},
            {"step":"ACTION",      "content":"Grounding response against live risk pipeline state (agent outputs available)."},
            {"step":"OBSERVATION", "content":f"Pipeline state loaded: {len(s.agent_outputs)} agent outputs. {len(s.alerts)} active alerts."},
            {"step":"FINAL",       "content":"Synthesizing citation-grounded response per SR 11-7 + NIST AI RMF standards."},
        ]

    def _generate_grounded_response(self, query: str, intent: str, s: AgentState, docs: List[Dict]) -> Dict:
        fraud  = s.agent_outputs.get("FraudIntelAgent",      {})
        credit = s.agent_outputs.get("CreditRiskAgent",      {})
        market = s.agent_outputs.get("MarketRiskAgent",      {})
        aml    = s.agent_outputs.get("AMLComplianceAgent",   {})
        govn   = s.agent_outputs.get("ModelGovernanceAgent", {})
        synth  = s.agent_outputs.get("RiskSynthesisAgent",   {})
        kpis   = synth.get("kpis", {})
        citations = [d["source"] for d in docs[:2]]

        RESP = {
            "fraud": (
                f"**Fraud Intelligence Report — XGBoost v4.2**\n\n"
                f"Current fraud status across {kpis.get('daily_txn_volume',0):,} daily transactions:\n\n"
                f"| Metric | Value |\n|--------|-------|\n"
                f"| Fraud Rate | {kpis.get('fraud_rate_pct',0):.3f}% |\n"
                f"| Detected Events | {kpis.get('fraud_detected',0):,} |\n"
                f"| Auto-Blocked | {kpis.get('blocked_transactions',0):,} |\n"
                f"| False Positive Rate | {kpis.get('false_positive_rate_pct',0):.2f}% |\n\n"
                f"Top fraud patterns: {', '.join(p['pattern'] for p in fraud.get('fraud_findings',[])[:3]) or 'See dashboard'}\n\n"
                f"SHAP adverse action codes generated per Reg B for all blocked transactions.\n\n"
                f"Per *{docs[0]['title'] if docs else 'Fraud SOP'}*: XGBoost score >0.92 → auto-block; "
                f"0.65–0.92 → step-up OTP authentication."
            ),
            "credit": (
                f"**Credit Risk Intelligence — CECL/ASC 326**\n\n"
                f"| KPI | Value |\n|-----|-------|\n"
                f"| Total Exposure | ${kpis.get('total_exposure_mm',0):.0f}M |\n"
                f"| ECL Provision | ${kpis.get('total_ecl_mm',0):.1f}M |\n"
                f"| ECL Coverage | {kpis.get('ecl_coverage_pct',0):.2f}% |\n"
                f"| 30+ DPD Loans | {kpis.get('dpd_30_plus',0):,} |\n"
                f"| Non-Accrual | {kpis.get('non_accrual_loans',0)} |\n\n"
                f"PD model: LightGBM v3.1 | LGD: Beta regression | EAD: Historical drawdown\n\n"
                f"Per *{docs[0]['title'] if docs else 'Credit Risk Policy'}*: CECL (ASC 326) provisions "
                f"computed monthly using ECL = PD × LGD × EAD with three macro scenarios."
            ),
            "market": (
                f"**Market Risk Dashboard — FRTB/Basel III**\n\n"
                f"| Metric | Value | Limit |\n|--------|-------|-------|\n"
                f"| Total VaR (1d, 99%) | ${kpis.get('total_var_mm',0):.1f}M | $85M |\n"
                f"| Limit Breaches | {kpis.get('var_limit_breaches',0)} desk(s) | 0 |\n"
                f"| FRTB Compliant | {'✅ Yes' if kpis.get('var_limit_breaches',0)==0 else '❌ Issues'} | — |\n\n"
                f"{'🔴 **VaR limit breach requires immediate CRO notification.**' if kpis.get('var_limit_breaches',0)>0 else '✅ All positions within approved limits.'}\n\n"
                f"Per *{docs[0]['title'] if docs else 'Market Risk VaR Policy'}*: Historical Simulation VaR "
                f"at 99% CI, 10-day holding period. Backtesting: ≤2.5 exceptions/year."
            ),
            "aml": (
                f"**BSA/AML Compliance Status**\n\n"
                f"| Metric | Count | Regulatory Action |\n|--------|-------|-------------------|\n"
                f"| AML Alerts | {kpis.get('aml_alerts',0):,} | Enhanced monitoring |\n"
                f"| CTR Filings Required | {kpis.get('ctr_filings',0)} | T+15 days (FinCEN) |\n"
                f"| SAR Candidates | {kpis.get('sar_candidates',0)} | T+30 days (FinCEN) |\n\n"
                f"Structuring detection active. Neo4j graph analysis: suspicious transaction patterns identified.\n\n"
                f"Per *{docs[0]['title'] if docs else 'AML/BSA Policy'}*: CTRs filed for cash >$10,000. "
                f"SARs filed within 30 days of detection per BSA/USA PATRIOT Act."
            ),
            "governance": (
                f"**Model Governance — SR 11-7 / NIST AI RMF**\n\n"
                f"| Category | Status |\n|----------|--------|\n"
                f"| SR 11-7 Compliant | {'✅' if kpis.get('sr11_7_compliant',True) else '❌ Violations detected'} |\n"
                f"| Model Drift Alerts | {kpis.get('model_drift_alerts',0)} models |\n"
                f"| Tier 1 SHAP Coverage | Active for all Tier 1 models |\n"
                f"| Bias Monitoring | Disparate impact testing per ECOA/Reg B |\n\n"
                f"MLflow model registry governs champion/challenger workflows with OPA/Conftest policy gates.\n\n"
                f"Per *{docs[0]['title'] if docs else 'SR 11-7 Policy'}*: Tier 1 models require independent "
                f"validation, annual revalidation, and SHAP explainability for all adverse actions."
            ),
            "compliance": (
                f"**Regulatory Compliance Dashboard**\n\n"
                f"Active frameworks: SOX ITGC, SR 11-7, BCBS 239, NIST AI RMF 1.0, BSA/AML, ECOA/Reg B, CECL/ASC 326\n\n"
                f"| Framework | Status | Next Milestone |\n|-----------|--------|----------------|\n"
                f"| SOX ITGC | ✅ Active | Q4 Audit |\n"
                f"| BCBS 239 | ✅ Active | Monthly T+5 Report |\n"
                f"| CCAR/DFAST | ✅ On track | Annual submission |\n"
                f"| NIST AI RMF | {'✅' if kpis.get('sr11_7_compliant',True) else '⚠️ Gaps'} | Semi-annual review |\n\n"
                f"Data lineage: All Tier 1 risk metrics tracked from source to regulatory report via Collibra + Apache Atlas."
            ),
            "general": (
                f"**Fifth Third Bank AI Risk Platform**\n\n"
                f"Enterprise risk intelligence across all domains:\n"
                f"• Fraud: {kpis.get('fraud_rate_pct',0):.3f}% rate | {kpis.get('blocked_transactions',0)} blocked\n"
                f"• Credit: ${kpis.get('total_ecl_mm',0):.1f}M ECL | {kpis.get('dpd_30_plus',0)} DPD30+\n"
                f"• Market: ${kpis.get('total_var_mm',0):.1f}M VaR | {kpis.get('var_limit_breaches',0)} breaches\n"
                f"• AML: {kpis.get('aml_alerts',0)} alerts | {kpis.get('sar_candidates',0)} SARs pending\n"
                f"• Model Gov: {kpis.get('model_drift_alerts',0)} drift alerts | SR 11-7: {'✅' if kpis.get('sr11_7_compliant',True) else '❌'}\n\n"
                f"Ask me about fraud patterns, credit risk, VaR limits, AML/BSA compliance, or model governance."
            ),
        }
        text = RESP.get(intent, RESP["general"])
        return {"text": text, "citations": citations}

    def _execute(self, s: AgentState) -> AgentState:
        self._think(s, "RegQueryAgent initialized — GraphRAG index ready for regulatory queries.")
        s.agent_outputs["RegQueryAgent"] = {
            "status": "READY", "mode": "INTERACTIVE",
            "policy_docs_indexed": len(s.context.get("policy_docs", {})),
            "rag_index": "ft53-banking-policies (Pinecone + Neo4j)",
            "conv_turns": len(self._conv_history),
        }
        return s


# ═══════════════════════════════════════════════════════════════════════════════
#  ORCHESTRATOR — LangGraph-style execution graph
# ═══════════════════════════════════════════════════════════════════════════════

class FifthThirdOrchestrator:
    """
    Manages 5-layer agent execution graph for Fifth Third Bank.

    Layer 1 (Parallel):    FraudIntelAgent, CreditRiskAgent, MarketRiskAgent
    Layer 2 (Dependent):   AMLComplianceAgent (needs Fraud A2A)
    Layer 3 (Governance):  ModelGovernanceAgent
    Layer 4 (Synthesis):   RiskSynthesisAgent (needs all L1-L3 outputs)
    Layer 5 (Interface):   RegQueryAgent
    """

    GRAPH_SPEC = {
        "nodes": [
            {"id":"FraudIntelAgent",     "layer":1,"type":"fraud",       "color":"#EF4444","model":"claude-3-5-sonnet-20241022"},
            {"id":"CreditRiskAgent",     "layer":1,"type":"credit",      "color":"#F59E0B","model":"claude-3-haiku-20240307"},
            {"id":"MarketRiskAgent",     "layer":1,"type":"market",      "color":"#8B5CF6","model":"claude-3-haiku-20240307"},
            {"id":"AMLComplianceAgent",  "layer":2,"type":"compliance",  "color":"#0071CE","model":"claude-3-5-sonnet-20241022"},
            {"id":"ModelGovernanceAgent","layer":3,"type":"governance",  "color":"#10B981","model":"claude-3-haiku-20240307"},
            {"id":"RiskSynthesisAgent",  "layer":4,"type":"synthesis",   "color":"#002D63","model":"claude-3-5-sonnet-20241022"},
            {"id":"RegQueryAgent",       "layer":5,"type":"interface",   "color":"#64748B","model":"claude-3-5-sonnet-20241022"},
        ],
        "edges": [
            {"from":"FraudIntelAgent",     "to":"AMLComplianceAgent",   "label":"sar_candidates",   "type":"regulatory"},
            {"from":"FraudIntelAgent",     "to":"RiskSynthesisAgent",   "label":"fraud_context",    "type":"data"},
            {"from":"CreditRiskAgent",     "to":"RiskSynthesisAgent",   "label":"cecl_summary",     "type":"data"},
            {"from":"MarketRiskAgent",     "to":"RiskSynthesisAgent",   "label":"var_summary",      "type":"alert"},
            {"from":"AMLComplianceAgent",  "to":"RiskSynthesisAgent",   "label":"aml_regulatory",   "type":"regulatory"},
            {"from":"ModelGovernanceAgent","to":"RiskSynthesisAgent",   "label":"governance_status","type":"data"},
            {"from":"RiskSynthesisAgent",  "to":"RegQueryAgent",        "label":"grounded_context", "type":"context"},
        ],
    }

    def __init__(self):
        self._agents = {
            "FraudIntelAgent":      FraudIntelAgent(),
            "CreditRiskAgent":      CreditRiskAgent(),
            "MarketRiskAgent":      MarketRiskAgent(),
            "AMLComplianceAgent":   AMLComplianceAgent(),
            "ModelGovernanceAgent": ModelGovernanceAgent(),
            "RiskSynthesisAgent":   RiskSynthesisAgent(),
            "RegQueryAgent":        RegQueryAgent(),
        }
        self._query_agent  = self._agents["RegQueryAgent"]
        self._current_state: Optional[AgentState] = None
        self._run_history: List[Dict] = []
        self._lock = threading.Lock()

    def run_pipeline(self, context: Dict, trigger: str = "SCHEDULED") -> AgentState:
        run_id = f"FTB-{uuid.uuid4().hex[:8].upper()}"
        t0     = time.perf_counter()

        state = AgentState(
            run_id=run_id, trigger=trigger, context=context,
            agent_outputs={}, messages=[], trace=[], alerts=[],
            decisions=[], hitl_queue=[], metadata={},
        )

        GRAPH = [
            ["FraudIntelAgent","CreditRiskAgent","MarketRiskAgent"],  # L1 parallel
            ["AMLComplianceAgent"],                                    # L2 dependent on L1
            ["ModelGovernanceAgent"],                                  # L3 governance
            ["RiskSynthesisAgent"],                                    # L4 synthesis
            ["RegQueryAgent"],                                         # L5 interface
        ]

        for layer_agents in GRAPH:
            for agent_name in layer_agents:
                state = self._agents[agent_name].run(state)

        elapsed = round((time.perf_counter() - t0) * 1000) / 1000
        state.metadata.update({
            "run_id":            run_id,
            "trigger":           trigger,
            "elapsed_sec":       elapsed,
            "total_messages":    len(state.messages),
            "total_alerts":      len(state.alerts),
            "total_decisions":   len(state.decisions),
            "total_trace_steps": len(state.trace),
            "hitl_count":        len(state.hitl_queue),
            "agent_stats":       {n: a.stats for n, a in self._agents.items()},
            "total_cost_usd":    round(sum(a._cost for a in self._agents.values()), 6),
            "total_tokens":      sum(a._tokens for a in self._agents.values()),
        })

        with self._lock:
            self._current_state = state
            self._run_history.append({
                "run_id": run_id, "ts": datetime.utcnow().isoformat(),
                "elapsed": elapsed, "status": state.status,
                "alerts": len(state.alerts), "hitl": len(state.hitl_queue),
            })
        return state

    def chat(self, query: str) -> Dict:
        with self._lock:
            if self._current_state is None:
                return {"response": "⚠️ Please run the agent pipeline first to initialize risk context.",
                        "citations":[],"react_trace":[],"rag_docs":[],"confidence":0,"llm_metadata":{},"ts":datetime.utcnow().isoformat(),"turn":0}
            return self._query_agent.chat(query, self._current_state)

    @property
    def current_state(self) -> Optional[AgentState]:
        return self._current_state

    def graph_spec(self) -> Dict:
        return self.GRAPH_SPEC

    @property
    def agent_stats(self) -> Dict:
        return {n: a.stats for n, a in self._agents.items()}
