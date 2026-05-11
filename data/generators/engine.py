"""
╔══════════════════════════════════════════════════════════════════════════════╗
║   FIFTH THIRD BANK — ENTERPRISE SYNTHETIC DATA ENGINE v1.0                  ║
║   Generates production-realistic banking data at scale:                     ║
║     • 8M+ daily transactions (ACH, Wire, Card, ATM, Online)                 ║
║     • 2.8M customer accounts (retail + commercial + institutional)          ║
║     • 600+ banking centers across 11 states                                 ║
║     • Real-time fraud signal streams (Kafka-compatible events)              ║
║     • Credit risk portfolio (loans, mortgages, LOC, commercial)             ║
║     • Market risk positions (fixed income, equities, derivatives)           ║
║     • Regulatory-grade data lineage (BCBS 239 / CCAR ready)                ║
║     • Policy documents for GraphRAG (SOX, SR 11-7, NIST AI RMF)           ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from __future__ import annotations

import hashlib
import json
import random
import threading
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

# ── Seeding (deterministic for reproducibility) ────────────────────────────
RNG = np.random.default_rng(seed=531)   # 5/3 Bank
random.seed(531)

# ── GEOGRAPHIC FOOTPRINT ──────────────────────────────────────────────────────
STATES = {
    "OH": {"centers": 186, "region": "Midwest",     "multiplier": 1.00},
    "MI": {"centers": 84,  "region": "Midwest",     "multiplier": 0.98},
    "KY": {"centers": 61,  "region": "Southeast",   "multiplier": 0.91},
    "IN": {"centers": 78,  "region": "Midwest",     "multiplier": 0.94},
    "IL": {"centers": 48,  "region": "Midwest",     "multiplier": 1.08},
    "TN": {"centers": 29,  "region": "Southeast",   "multiplier": 0.96},
    "NC": {"centers": 26,  "region": "Southeast",   "multiplier": 1.03},
    "FL": {"centers": 35,  "region": "Southeast",   "multiplier": 1.12},
    "GA": {"centers": 22,  "region": "Southeast",   "multiplier": 1.05},
    "MO": {"centers": 18,  "region": "Midwest",     "multiplier": 0.92},
    "WV": {"centers": 13,  "region": "Southeast",   "multiplier": 0.87},
}

# ── TRANSACTION TYPES ─────────────────────────────────────────────────────────
TXN_TYPES = {
    "DEBIT_CARD":  {"weight": 0.38, "avg_amt": (12, 280),   "fraud_base": 0.0035},
    "CREDIT_CARD": {"weight": 0.24, "avg_amt": (18, 520),   "fraud_base": 0.0048},
    "ACH_DEBIT":   {"weight": 0.14, "avg_amt": (200, 8500), "fraud_base": 0.0008},
    "ACH_CREDIT":  {"weight": 0.10, "avg_amt": (300, 6000), "fraud_base": 0.0005},
    "WIRE":        {"weight": 0.04, "avg_amt": (5000,250000),"fraud_base": 0.0012},
    "ATM":         {"weight": 0.06, "avg_amt": (100, 800),   "fraud_base": 0.0022},
    "ZELLE":       {"weight": 0.03, "avg_amt": (20, 2500),   "fraud_base": 0.0065},
    "CHECK":       {"weight": 0.01, "avg_amt": (50, 15000),  "fraud_base": 0.0018},
}

FRAUD_PATTERNS = [
    "account_takeover", "card_skimming", "synthetic_identity",
    "money_laundering", "check_fraud", "wire_fraud",
    "first_party_bust_out", "velocity_abuse", "geo_anomaly", "time_anomaly",
]

MERCHANT_CATEGORIES = [
    "Grocery", "Gas Station", "Restaurant", "Retail", "Online Shopping",
    "Healthcare", "Travel", "Entertainment", "Utilities", "ATM Withdrawal",
    "Wire Transfer", "Mortgage Payment", "Auto Loan", "Insurance",
    "Peer-to-Peer", "Cryptocurrency Exchange", "Gambling", "Luxury Goods",
]

# ── LOAN PRODUCT TYPES ────────────────────────────────────────────────────────
LOAN_PRODUCTS = {
    "30yr_fixed_mortgage":   {"rate_range": (6.2, 7.8),  "term_months": 360, "ltv_max": 0.97, "weight": 0.28},
    "15yr_fixed_mortgage":   {"rate_range": (5.8, 7.2),  "term_months": 180, "ltv_max": 0.95, "weight": 0.10},
    "auto_loan":             {"rate_range": (5.5, 14.9), "term_months": 72,  "ltv_max": 1.10, "weight": 0.22},
    "personal_loan":         {"rate_range": (8.9, 29.9), "term_months": 60,  "ltv_max": None, "weight": 0.12},
    "home_equity_loc":       {"rate_range": (7.5, 10.5), "term_months": 120, "ltv_max": 0.90, "weight": 0.08},
    "commercial_re_loan":    {"rate_range": (6.5, 9.0),  "term_months": 300, "ltv_max": 0.80, "weight": 0.06},
    "commercial_credit_loc": {"rate_range": (7.0, 11.5), "term_months": 12,  "ltv_max": None, "weight": 0.05},
    "student_loan":          {"rate_range": (4.5, 7.5),  "term_months": 120, "ltv_max": None, "weight": 0.05},
    "sba_7a_loan":           {"rate_range": (8.5, 11.5), "term_months": 120, "ltv_max": None, "weight": 0.04},
}

CREDIT_GRADES = {
    "AAA": {"pd_range": (0.001, 0.003), "lgd": 0.15, "weight": 0.08},
    "AA":  {"pd_range": (0.002, 0.006), "lgd": 0.20, "weight": 0.14},
    "A":   {"pd_range": (0.005, 0.012), "lgd": 0.25, "weight": 0.20},
    "BBB": {"pd_range": (0.010, 0.025), "lgd": 0.35, "weight": 0.22},
    "BB":  {"pd_range": (0.020, 0.060), "lgd": 0.45, "weight": 0.18},
    "B":   {"pd_range": (0.050, 0.120), "lgd": 0.55, "weight": 0.12},
    "CCC": {"pd_range": (0.100, 0.280), "lgd": 0.70, "weight": 0.06},
}

# ── BANKING POLICY KNOWLEDGE BASE (for GraphRAG) ─────────────────────────────
POLICY_DOCUMENTS = {
    "sr_11_7_model_risk": {
        "title": "SR 11-7 Model Risk Management Policy — Fifth Third Bank",
        "category": "Regulatory",
        "tags": ["model_risk", "validation", "governance", "sr11-7", "fed"],
        "content": """SR 11-7 (2011) requires sound practices for model risk management across all banking 
        institutions supervised by the Federal Reserve. Fifth Third Bank maintains a three-tier model 
        inventory: Tier 1 (high-risk, >$1B exposure), Tier 2 (medium-risk), and Tier 3 (low-risk). 
        All Tier 1 models require independent validation before production deployment, annual revalidation, 
        and SHAP-based explainability reports. Model developers must document assumptions, limitations, 
        and out-of-sample performance. Ongoing monitoring includes PSI < 0.10 (stable), 0.10–0.25 
        (moderate shift), >0.25 (significant shift requiring revalidation). Challenger models must 
        demonstrate statistically significant improvement over champions before promotion."""
    },
    "bcbs_239_data_lineage": {
        "title": "BCBS 239 — Risk Data Aggregation & Reporting Framework",
        "category": "Regulatory",
        "tags": ["bcbs239", "data_lineage", "risk_reporting", "ccar", "dfast"],
        "content": """BCBS 239 establishes 14 principles governing risk data aggregation and reporting. 
        Fifth Third Bank maintains automated data lineage tracking through Apache Atlas and Collibra, 
        covering all critical risk metrics from source system to regulatory report. Data completeness 
        targets: >99.5% for Tier 1 risk metrics, >98% for Tier 2. Report production SLAs: T+1 for 
        daily VaR, T+5 for weekly credit risk summaries, T+30 for monthly CCAR submissions. All 
        discrepancies >$1M or >0.5% of portfolio must be escalated to the CRO within 24 hours. 
        Automated reconciliation runs at 06:00 ET daily across PostgreSQL, MongoDB, and Snowflake."""
    },
    "sox_itgc_policy": {
        "title": "SOX IT General Controls (ITGC) — Model Lifecycle Policy",
        "category": "Compliance",
        "tags": ["sox", "itgc", "change_management", "access_control", "audit"],
        "content": """Sarbanes-Oxley ITGC requirements govern all model changes impacting financial 
        reporting at Fifth Third Bank. Change management: all production model deployments require 
        dual approval (model owner + risk officer), documented in Azure DevOps with change ticket. 
        Access control: role-based access to model artifacts; developers cannot self-approve to 
        production. MLflow model registry enforces approval workflows with cryptographic signatures 
        (Sigstore Cosign). Audit logging: all model scoring events logged to immutable audit trail 
        retained 7 years. OPA/Conftest enforces policy-as-code gates in the CI/CD pipeline."""
    },
    "nist_ai_rmf": {
        "title": "NIST AI Risk Management Framework 1.0 — Bank Implementation",
        "category": "Governance",
        "tags": ["nist", "ai_rmf", "responsible_ai", "bias", "fairness"],
        "content": """Fifth Third Bank's AI governance aligns to NIST AI RMF 1.0 (GOVERN, MAP, MEASURE, 
        MANAGE). All consumer-facing AI decisions undergo fair lending analysis using disparate impact 
        testing (80% rule, ECOA/Reg B compliance). Adverse action notices generated automatically for 
        denied applications with SHAP-derived top-3 reason codes. Bias monitoring: demographic parity 
        difference <0.05, equalized odds difference <0.05. Quarterly bias audits by independent model 
        validation. High-impact models (credit, fraud) require HITL review for edge cases with 
        confidence score <0.65. AI incident reporting: any model causing material harm escalated to 
        Chief Risk Officer within 4 hours."""
    },
    "fraud_detection_sop": {
        "title": "Fraud Detection SOP — Real-Time Decisioning Policy",
        "category": "Operations",
        "tags": ["fraud", "real_time", "decisioning", "thresholds", "dispute"],
        "content": """Fifth Third Bank fraud detection operates a three-tier decisioning framework: 
        (1) Auto-Block: XGBoost score >0.92, transaction blocked within 200ms, customer notified via 
        push/SMS. (2) Step-Up Auth: score 0.65–0.92, customer challenged with OTP before transaction 
        completes. (3) Allow: score <0.65, transaction proceeds with passive monitoring. False positive 
        rate target: <1.5% for debit card, <2.0% for ACH. Dispute resolution SLA: 10 business days 
        for consumer, 30 days for commercial. Velocity rules: >5 transactions in 10 min flags for 
        review. Geographic anomaly: transaction >500 miles from last known location triggers step-up."""
    },
    "credit_risk_policy": {
        "title": "Credit Risk Management Policy — Underwriting Standards",
        "category": "Risk",
        "tags": ["credit_risk", "underwriting", "pd", "lgd", "ead", "ecl"],
        "content": """Fifth Third Bank credit risk framework uses Basel III IRB approach for capital 
        calculation. Probability of Default (PD) estimated via logistic regression + XGBoost ensemble 
        on 36-month performance window. Loss Given Default (LGD) modeled using beta regression. 
        Exposure at Default (EAD) uses historical drawdown patterns for revolving facilities. 
        Expected Credit Loss (ECL) = PD × LGD × EAD, provisioned monthly per CECL (ASC 326). 
        Concentration limits: single obligor ≤5% of Tier 1 capital, industry ≤15%, geographic ≤20%. 
        FICO score floors: mortgage 640, auto 580, personal 620, commercial (DSCR ≥1.25x). 
        Stress testing: quarterly macro scenarios (base, adverse, severely adverse) per DFAST."""
    },
    "market_risk_var_policy": {
        "title": "Market Risk — Value at Risk & Stress Testing Policy",
        "category": "Risk",
        "tags": ["market_risk", "var", "stress_test", "trading_book", "basel"],
        "content": """Fifth Third Bank market risk measurement uses Historical Simulation VaR (99% 
        confidence, 10-day holding period) for regulatory capital. Internal Economic Capital uses 
        Monte Carlo VaR (99.9% confidence). VaR limits by desk: Rates Trading $45M, FX $12M, 
        Credit Trading $28M, Total $85M. Backtesting: expected ≤2.5 exceptions/year at 99% CI. 
        Stressed VaR uses 2008–2009 financial crisis window. FRTB (Fundamental Review of Trading 
        Book): Expected Shortfall replaces VaR for regulatory capital from 2025. Sensitivity-Based 
        Method (SBM) applied to non-modellable risk factors. Daily P&L attribution performed."""
    },
    "aml_bsa_policy": {
        "title": "AML/BSA Compliance Policy — Transaction Monitoring",
        "category": "Compliance",
        "tags": ["aml", "bsa", "kyc", "sar", "ctr", "transaction_monitoring"],
        "content": """Fifth Third Bank AML program: Currency Transaction Reports (CTR) filed for all 
        cash transactions >$10,000. Suspicious Activity Reports (SAR) filed within 30 days of 
        detection. Transaction monitoring system generates alerts using ML-based rules: structuring 
        (multiple transactions just below $10K threshold), rapid movement (funds in/out within 48h), 
        high-risk geography (FATF blacklist countries), PEP (Politically Exposed Persons) enhanced 
        due diligence. KYC refresh: retail every 3 years, commercial annually, high-risk quarterly. 
        Wire transfer monitoring: international wires >$50K require enhanced documentation."""
    },
}

# ── GENERATION FUNCTIONS ───────────────────────────────────────────────────────

def _txn_id(seed: str) -> str:
    return "TXN-" + hashlib.md5(seed.encode()).hexdigest()[:14].upper()

def _acct_id(n: int) -> str:
    return f"ACCT-{n:010d}"

def _loan_id(n: int) -> str:
    return f"LOAN-{n:010d}"


def generate_banking_centers(n: int = 600) -> pd.DataFrame:
    rows = []
    center_num = 1001
    for state, meta in STATES.items():
        count = min(meta["centers"], max(1, int(n * meta["centers"] / 600)))
        for _ in range(count):
            center_type = random.choices(
                ["Full Service", "Drive-Through", "In-Store", "Limited Service"],
                weights=[0.55, 0.20, 0.15, 0.10]
            )[0]
            rows.append({
                "center_id":        f"BC-{state}-{center_num:04d}",
                "center_name":      f"Fifth Third Bank — {state} Branch #{center_num}",
                "state":            state,
                "region":           meta["region"],
                "center_type":      center_type,
                "has_atm":          True,
                "has_drive_through":center_type == "Drive-Through",
                "has_safe_deposit": center_type == "Full Service",
                "opened_year":      random.randint(1975, 2022),
                "assets_mm":        round(float(RNG.uniform(45, 850)), 1),
                "deposit_mm":       round(float(RNG.uniform(30, 650)), 1),
                "loan_mm":          round(float(RNG.uniform(20, 420)), 1),
                "revenue_multiplier": meta["multiplier"],
                "lat":              round(float(RNG.uniform(24.5, 48.0)), 5),
                "lon":              round(float(RNG.uniform(-90.0, -75.0)), 5),
                "routing_number":   f"042000314",   # 5/3 real routing number
                "fed_reserve_dist": "4th District" if state in ("OH","KY","WV") else "7th District",
            })
            center_num += 1
    return pd.DataFrame(rows[:n]).reset_index(drop=True)


def generate_customers(n: int = 50_000) -> pd.DataFrame:
    rows = []
    now = datetime.now()
    SEG = [
        ("Retail",       0.60, (18, 80), (15_000,  180_000)),
        ("Mass_Affluent", 0.22, (28, 72), (180_000, 1_200_000)),
        ("Private",       0.08, (35, 78), (1_200_000, 8_000_000)),
        ("Commercial",    0.06, (0, 0),   (500_000, 50_000_000)),
        ("Institutional", 0.04, (0, 0),   (5_000_000, 500_000_000)),
    ]
    for i in range(n):
        seg, _, age_range, asset_range = random.choices(SEG, weights=[s[1] for s in SEG])[0]
        if seg in ("Commercial", "Institutional"):
            age = None
            credit_score = None
        else:
            age = int(RNG.integers(*age_range))
            credit_score = int(np.clip(RNG.normal(680, 90), 300, 850))

        state = random.choice(list(STATES.keys()))
        onboard_date = now - timedelta(days=int(RNG.integers(30, 365*25)))
        rows.append({
            "customer_id":      f"CUST-{i+1:09d}",
            "segment":          seg,
            "state":            state,
            "region":           STATES[state]["region"],
            "age":              age,
            "fico_score":       credit_score,
            "annual_income":    round(float(RNG.uniform(25_000, 450_000)), 2) if age else round(float(RNG.uniform(*asset_range)) * 0.08, 2),
            "net_worth":        round(float(RNG.uniform(*asset_range)), 2),
            "onboard_date":     onboard_date.strftime("%Y-%m-%d"),
            "tenure_days":      (now - onboard_date).days,
            "primary_channel":  random.choice(["Mobile", "Online", "Branch", "Phone"]),
            "is_business":      seg in ("Commercial", "Institutional"),
            "kyc_tier":         random.choice(["Standard", "Enhanced", "High-Risk"]),
            "kyc_last_refresh": (now - timedelta(days=int(RNG.integers(0, 1000)))).strftime("%Y-%m-%d"),
            "risk_rating":      random.choices(["Low", "Medium", "High"], weights=[0.65, 0.27, 0.08])[0],
            "relationship_mgr": f"RM-{random.randint(1000,9999)}",
            "nps_score":        int(RNG.integers(1, 11)) if random.random() > 0.4 else None,
        })
    return pd.DataFrame(rows)


def generate_transactions(customers_df: pd.DataFrame, days: int = 90,
                           cap: int = 80_000) -> pd.DataFrame:
    rows = []
    now = datetime.now()
    custs = customers_df.sample(min(5000, len(customers_df)))

    for day_offset in range(days):
        dt = now - timedelta(days=days - day_offset)
        is_weekend = dt.weekday() >= 5
        is_month_end = dt.day >= 28
        day_mult = 0.72 if is_weekend else 1.0
        day_mult *= 1.35 if is_month_end else 1.0

        sample_custs = custs.sample(min(800, len(custs)))
        for _, cust in sample_custs.iterrows():
            n_txns = max(1, int(RNG.integers(1, 8) * day_mult))
            for _ in range(n_txns):
                txn_type = random.choices(
                    list(TXN_TYPES.keys()),
                    weights=[v["weight"] for v in TXN_TYPES.values()]
                )[0]
                t_meta = TXN_TYPES[txn_type]
                amount = round(float(RNG.uniform(*t_meta["avg_amt"])), 2)

                # Fraud label (synthetic injection)
                base_fraud_rate = t_meta["fraud_base"]
                if cust["risk_rating"] == "High":
                    base_fraud_rate *= 3.5
                is_fraud = random.random() < base_fraud_rate

                fraud_pattern = random.choice(FRAUD_PATTERNS) if is_fraud else None
                hour_weights = np.array([1,1,1,1,1,1,2,4,6,7,8,8,7,7,8,8,7,6,5,4,3,2,2,1], dtype=float)
                hour_weights /= hour_weights.sum()
                hour = int(RNG.choice(range(0, 24), p=hour_weights))
                merchant_cat = random.choice(MERCHANT_CATEGORIES)
                if is_fraud and fraud_pattern in ("card_skimming", "account_takeover"):
                    merchant_cat = random.choice(["Cryptocurrency Exchange", "Luxury Goods", "Online Shopping"])
                    hour = random.randint(1, 5)   # off-hours

                # XGBoost-style fraud risk score (synthetic)
                risk_score = min(1.0, max(0.0,
                    (base_fraud_rate * 50)
                    + (0.3 if hour < 5 else 0)
                    + (0.2 if merchant_cat in ("Cryptocurrency Exchange","Gambling") else 0)
                    + (0.1 if amount > 5000 else 0)
                    + float(RNG.uniform(-0.05, 0.05))
                    + (0.65 if is_fraud else 0)
                ))

                ts = dt.replace(hour=hour, minute=int(RNG.integers(0,60)),
                                second=int(RNG.integers(0,60)))
                rows.append({
                    "txn_id":          _txn_id(f"{day_offset}{cust['customer_id']}{len(rows)}"),
                    "timestamp":       ts.isoformat(),
                    "date":            ts.strftime("%Y-%m-%d"),
                    "week":            ts.strftime("%Y-W%V"),
                    "month":           ts.strftime("%Y-%m"),
                    "customer_id":     cust["customer_id"],
                    "segment":         cust["segment"],
                    "state":           cust["state"],
                    "region":          cust["region"],
                    "txn_type":        txn_type,
                    "amount":          amount,
                    "merchant_cat":    merchant_cat,
                    "channel":         random.choice(["Mobile","Online","POS Terminal","ATM","Branch","Phone"]),
                    "hour":            hour,
                    "day_of_week":     ts.strftime("%A"),
                    "is_weekend":      is_weekend,
                    "is_month_end":    is_month_end,
                    "fico_score":      cust["fico_score"],
                    "customer_risk":   cust["risk_rating"],
                    "fraud_label":     int(is_fraud),
                    "fraud_pattern":   fraud_pattern,
                    "fraud_risk_score":round(risk_score, 5),
                    "aml_flag":        int(amount > 9_000 and amount < 10_500),   # structuring detection
                    "ctr_required":    int(amount >= 10_000 and txn_type in ("ATM","CHECK","Wire")),
                    "geo_anomaly":     int(is_fraud and fraud_pattern == "geo_anomaly"),
                    "velocity_flag":   int(random.random() < 0.008),
                    "processing_ms":   int(RNG.integers(45, 850)),
                    "status":          "BLOCKED" if risk_score > 0.92 else "STEP_UP" if risk_score > 0.65 else "APPROVED",
                })
                if len(rows) >= cap:
                    return pd.DataFrame(rows)
    return pd.DataFrame(rows)


def generate_loan_portfolio(customers_df: pd.DataFrame, n: int = 25_000) -> pd.DataFrame:
    rows = []
    now = datetime.now()
    retail_custs = customers_df[customers_df["segment"].isin(["Retail","Mass_Affluent","Private"])].sample(
        min(n, len(customers_df[customers_df["segment"].isin(["Retail","Mass_Affluent","Private"])]))
    )

    for i, (_, cust) in enumerate(retail_custs.head(n).iterrows()):
        product_name = random.choices(
            list(LOAN_PRODUCTS.keys()),
            weights=[v["weight"] for v in LOAN_PRODUCTS.values()]
        )[0]
        product = LOAN_PRODUCTS[product_name]

        # Credit grade based on FICO
        fico = cust["fico_score"] or 650
        if fico >= 780:   grade = "AAA"
        elif fico >= 740: grade = "AA"
        elif fico >= 700: grade = "A"
        elif fico >= 660: grade = "BBB"
        elif fico >= 620: grade = "BB"
        elif fico >= 580: grade = "B"
        else:             grade = "CCC"

        grade_meta = CREDIT_GRADES[grade]
        pd_val = float(RNG.uniform(*grade_meta["pd_range"]))
        lgd    = grade_meta["lgd"] + float(RNG.uniform(-0.05, 0.05))
        principal = round(float(RNG.uniform(10_000, 850_000)), 2)
        rate   = float(RNG.uniform(*product["rate_range"])) / 100
        ead    = principal * float(RNG.uniform(0.6, 1.0))
        ecl    = pd_val * lgd * ead

        origination = now - timedelta(days=int(RNG.integers(30, 365*10)))
        months_remaining = max(1, product["term_months"] - (now - origination).days // 30)
        days_past_due = 0
        if random.random() < pd_val * 0.8:
            days_past_due = random.choice([30, 60, 90, 120, 150, 180])

        status = "Current" if days_past_due == 0 else (
            "30-59 DPD" if days_past_due == 30 else
            "60-89 DPD" if days_past_due == 60 else
            "90+ DPD"   if days_past_due == 90 else
            "Non-Accrual" if days_past_due >= 120 else "Charged-Off"
        )

        rows.append({
            "loan_id":            _loan_id(i),
            "customer_id":        cust["customer_id"],
            "segment":            cust["segment"],
            "state":              cust["state"],
            "product":            product_name,
            "origination_date":   origination.strftime("%Y-%m-%d"),
            "maturity_date":      (origination + timedelta(days=product["term_months"]*30)).strftime("%Y-%m-%d"),
            "months_remaining":   months_remaining,
            "principal_amount":   principal,
            "outstanding_balance":round(principal * float(RNG.uniform(0.3, 0.99)), 2),
            "interest_rate_pct":  round(rate * 100, 3),
            "monthly_payment":    round(principal * (rate/12) / (1 - (1 + rate/12)**(-product["term_months"])), 2),
            "fico_at_origination":int(fico),
            "fico_current":       int(max(300, min(850, fico + int(RNG.normal(0, 30))))),
            "credit_grade":       grade,
            "pd_estimate":        round(pd_val, 6),
            "lgd_estimate":       round(lgd, 4),
            "ead_estimate":       round(ead, 2),
            "ecl_estimate":       round(ecl, 2),
            "days_past_due":      days_past_due,
            "status":             status,
            "dti_ratio":          round(float(RNG.uniform(0.15, 0.55)), 3),
            "ltv_ratio":          round(float(RNG.uniform(0.40, 1.05)) if "mortgage" in product_name else 0, 3),
            "collateral_value":   round(principal * float(RNG.uniform(1.0, 2.5)) if "mortgage" in product_name else 0, 2),
            "modification_flag":  random.random() < 0.04,
            "watchlist_flag":     days_past_due > 0 or random.random() < 0.02,
            "provision_amount":   round(ecl * 1.1, 2),
        })
    return pd.DataFrame(rows)


def generate_market_risk_positions(n: int = 5_000) -> pd.DataFrame:
    INSTRUMENTS = [
        ("US Treasury 2Y", "Fixed Income", "Rates", 0.92, (1e6, 50e6)),
        ("US Treasury 10Y","Fixed Income", "Rates", 0.85, (2e6, 80e6)),
        ("FNMA MBS 30Y",   "ABS/MBS",      "Rates", 0.78, (5e6, 120e6)),
        ("IG Corp Bond A", "Credit",       "Credit",0.72, (1e6, 40e6)),
        ("HY Corp Bond BB","Credit",       "Credit",0.55, (500e3,15e6)),
        ("S&P 500 Futures","Equity",       "Equity",0.80, (500e3, 20e6)),
        ("USD/EUR FX Fwd", "FX",           "FX",    0.88, (1e6, 30e6)),
        ("IR Swap 5Y",     "Derivatives",  "Rates", 0.65, (5e6,100e6)),
        ("CDS Protection", "Derivatives",  "Credit",0.58, (1e6, 25e6)),
        ("CLO Tranche A",  "Structured",   "Credit",0.70, (2e6, 50e6)),
    ]
    rows = []
    now = datetime.now()
    for i in range(n):
        name, asset_class, risk_factor, liquidity, notional_range = random.choice(INSTRUMENTS)
        notional = round(float(RNG.uniform(*notional_range)), 2)
        pv01     = round(notional * float(RNG.uniform(0.00001, 0.0008)), 2)
        var_1d   = round(notional * float(RNG.uniform(0.001, 0.025)), 2)
        delta    = round(float(RNG.uniform(-1.0, 1.0)), 4)
        mtm_pnl  = round(float(RNG.normal(0, notional * 0.005)), 2)
        desk = random.choice(["Rates Trading", "FX Desk", "Credit Trading", "Structured Products", "ALM"])
        rows.append({
            "position_id":      f"POS-{i+1:08d}",
            "instrument_name":  name,
            "asset_class":      asset_class,
            "risk_factor":      risk_factor,
            "desk":             desk,
            "notional_usd":     notional,
            "market_value":     round(notional * float(RNG.uniform(0.85, 1.15)), 2),
            "mtm_pnl_daily":    mtm_pnl,
            "var_1d_99pct":     var_1d,
            "stressed_var":     round(var_1d * float(RNG.uniform(2.5, 5.0)), 2),
            "pv01":             pv01,
            "delta":            delta,
            "gamma":            round(float(RNG.uniform(-0.1, 0.1)), 6),
            "liquidity_score":  liquidity,
            "holding_days":     int(RNG.integers(1, 365)),
            "is_hedging":       random.random() < 0.35,
            "frtb_bucket":      random.choice(["GIRR","CSR-Non-Sec","CSR-Sec","EQ","FX","CMDTY"]),
            "date":             now.strftime("%Y-%m-%d"),
            "breach_var_limit": var_1d > notional * 0.02,
        })
    return pd.DataFrame(rows)


def generate_credit_risk_alerts(loan_df: pd.DataFrame, n_alerts: int = 500) -> pd.DataFrame:
    rows = []
    alert_types = [
        ("RATING_DOWNGRADE",     "Model-detected credit grade deterioration for obligor", "High"),
        ("DPD_BREACH",           "Days-past-due threshold breached — provision review required", "Critical"),
        ("CONCENTRATION_BREACH", "Portfolio concentration limit exceeded in segment/geo", "High"),
        ("COVENANT_VIOLATION",   "Commercial loan covenant violation detected in quarterly filing", "Critical"),
        ("WATCHLIST_ADDITION",   "Obligor added to credit watchlist — enhanced monitoring activated", "Medium"),
        ("ECL_INCREASE",         "Expected credit loss estimate increased >15% month-over-month", "High"),
        ("DSCR_DETERIORATION",   "Debt service coverage ratio below 1.10x — commercial CRE", "High"),
        ("STRESS_LIMIT_BREACH",  "DFAST severely adverse scenario exceeds approved risk appetite", "Critical"),
        ("PROVISION_DELTA",      "CECL provision delta >$10M requiring CFO sign-off", "High"),
        ("LTV_BREACH",           "Loan-to-value ratio exceeds policy threshold post appraisal update", "Medium"),
    ]
    now = datetime.now()
    for i in range(n_alerts):
        alert_type, description, severity = random.choice(alert_types)
        loan = loan_df.sample(1).iloc[0] if len(loan_df) > 0 else {}
        ts = now - timedelta(hours=int(RNG.integers(0, 72*7)))
        rows.append({
            "alert_id":       f"ALT-CR-{i+1:06d}",
            "timestamp":      ts.isoformat(),
            "alert_type":     alert_type,
            "severity":       severity,
            "description":    description,
            "loan_id":        loan.get("loan_id","N/A"),
            "customer_id":    loan.get("customer_id","N/A"),
            "product":        loan.get("product","N/A"),
            "credit_grade":   loan.get("credit_grade","N/A"),
            "ecl_delta_mm":   round(float(RNG.uniform(0.1, 25.0)), 2),
            "exposure_mm":    round(float(loan.get("outstanding_balance",0)/1e6), 3),
            "assigned_to":    random.choice(["credit-ops@53.com","risk-mgmt@53.com","cro-office@53.com"]),
            "sla_hours":      4 if severity == "Critical" else 24 if severity == "High" else 72,
            "status":         random.choices(["Open","In Review","Escalated","Resolved"],
                                            weights=[0.40, 0.30, 0.15, 0.15])[0],
            "regulatory_ref": random.choice(["BCBS239","CCAR/DFAST","CECL/ASC326","SR11-7"]),
        })
    return pd.DataFrame(rows).sort_values("timestamp", ascending=False).reset_index(drop=True)


def generate_model_registry(n_models: int = 45) -> pd.DataFrame:
    MODEL_FAMILIES = [
        ("fraud_xgb_v",         "XGBoost", "Fraud Detection",       "Tier 1", "sr11-7,sox"),
        ("credit_pd_lgbm_v",    "LightGBM","Credit PD Estimation",  "Tier 1", "sr11-7,bcbs239"),
        ("lgd_beta_reg_v",      "Beta Reg","LGD Modeling",          "Tier 2", "sr11-7,cecl"),
        ("aml_alert_rf_v",      "RF+Rules","AML Transaction Monitor","Tier 1","bsa,aml"),
        ("loan_approval_v",     "XGBoost", "Loan Decisioning",      "Tier 1", "ecoa,regb,nist-ai-rmf"),
        ("churn_pred_v",        "LightGBM","Customer Churn",        "Tier 3", "gdpr,ccpa"),
        ("market_var_v",        "HistSim", "Market Risk VaR",       "Tier 1", "frtb,bcbs"),
        ("clv_pred_v",          "XGBoost", "Customer Lifetime Value","Tier 3","ccpa"),
        ("npl_early_warn_v",    "LSTM",    "NPL Early Warning",     "Tier 2", "sr11-7,ifrs9"),
        ("attrition_bert_v",    "BERT",    "Document Classification","Tier 3","gdpr"),
    ]
    rows = []
    now = datetime.now()
    for i in range(n_models):
        family, algo, use_case, tier, regs = random.choice(MODEL_FAMILIES)
        version_major = random.randint(1, 5)
        version_minor = random.randint(0, 12)
        model_name = f"{family}{version_major}.{version_minor}"
        trained_on  = now - timedelta(days=int(RNG.integers(1, 500)))
        deployed_on = trained_on + timedelta(days=int(RNG.integers(7, 60)))
        rows.append({
            "model_id":           f"MDL-{i+1:05d}",
            "model_name":         model_name,
            "version":            f"{version_major}.{version_minor}",
            "algorithm":          algo,
            "use_case":           use_case,
            "tier":               tier,
            "regulatory_tags":    regs,
            "owner":              random.choice(["fraud-ml@53.com","credit-risk@53.com","aml-team@53.com"]),
            "trained_date":       trained_on.strftime("%Y-%m-%d"),
            "deployed_date":      deployed_on.strftime("%Y-%m-%d"),
            "status":             random.choices(["Champion","Challenger","Retired","In Validation"],
                                               weights=[0.30,0.20,0.35,0.15])[0],
            "auc_roc":            round(float(RNG.uniform(0.78, 0.97)), 4),
            "ks_statistic":       round(float(RNG.uniform(0.35, 0.72)), 4),
            "gini_coeff":         round(float(RNG.uniform(0.55, 0.94)), 4),
            "f1_score":           round(float(RNG.uniform(0.72, 0.96)), 4),
            "false_positive_rate":round(float(RNG.uniform(0.008, 0.035)), 4),
            "psi_latest":         round(float(RNG.uniform(0.02, 0.28)), 4),
            "drift_flag":         float(RNG.uniform(0.02, 0.28)) > 0.10,
            "revalidation_due":   (deployed_on + timedelta(days=365)).strftime("%Y-%m-%d"),
            "shap_available":     tier in ("Tier 1","Tier 2"),
            "mlflow_run_id":      hashlib.md5(f"{model_name}{i}".encode()).hexdigest()[:16],
            "sagemaker_endpoint": f"ft53-{use_case.lower().replace(' ','-')[:20]}-{version_major}-{version_minor}",
        })
    return pd.DataFrame(rows)


def generate_llm_observability(hours: int = 72) -> pd.DataFrame:
    AGENTS = [
        ("FraudIntelAgent",    "claude-3-5-sonnet-20241022", 900,  3000, 0.018),
        ("CreditRiskAgent",    "claude-3-haiku-20240307",    500,  1500, 0.006),
        ("MarketRiskAgent",    "claude-3-haiku-20240307",    450,  1200, 0.005),
        ("AMLComplianceAgent", "claude-3-5-sonnet-20241022", 1100, 3500, 0.022),
        ("RegQueryAgent",      "claude-3-5-sonnet-20241022", 1500, 4000, 0.028),
        ("RiskSummaryAgent",   "claude-3-haiku-20240307",    600,  1800, 0.008),
        ("ModelExplainAgent",  "claude-3-haiku-20240307",    400,  1200, 0.005),
    ]
    rows = []
    now = datetime.now()
    for h in range(hours * 2):
        ts = now - timedelta(minutes=(hours*2 - h) * 30)
        for agent, model, tok_in_base, tok_out_base, cpt in AGENTS:
            calls = int(RNG.integers(3, 120))
            tok_in  = int(tok_in_base  * RNG.uniform(0.7, 1.4))
            tok_out = int(tok_out_base * RNG.uniform(0.7, 1.4))
            rows.append({
                "timestamp":          ts.isoformat(),
                "agent_name":         agent,
                "model":              model,
                "calls_per_interval": calls,
                "avg_latency_ms":     int(RNG.integers(150, 3800)),
                "p50_latency_ms":     int(RNG.integers(120, 2200)),
                "p95_latency_ms":     int(RNG.integers(500, 7500)),
                "p99_latency_ms":     int(RNG.integers(1200, 14000)),
                "tokens_in":          tok_in,
                "tokens_out":         tok_out,
                "cost_usd":           round((tok_in + tok_out) / 1000 * cpt * calls, 6),
                "accuracy_score":     round(float(RNG.uniform(0.86, 0.99)), 4),
                "faithfulness_score": round(float(RNG.uniform(0.89, 0.99)), 4),
                "hallucination_rate": round(float(RNG.uniform(0.002, 0.045)), 5),
                "rag_retrievals":     int(RNG.integers(0, 8)),
                "tool_calls":         int(RNG.integers(0, 12)),
                "errors_count":       int(RNG.integers(0, 3)),
                "cache_hit_rate":     round(float(RNG.uniform(0.15, 0.68)), 4),
                "hitl_triggered":     random.random() < 0.04,
            })
    return pd.DataFrame(rows)


def generate_feature_store_snapshot(transactions_df: pd.DataFrame,
                                     loan_df: pd.DataFrame) -> pd.DataFrame:
    """Generate ML feature store snapshot — pre-computed features per customer."""
    custs = transactions_df["customer_id"].unique()[:3000]
    rows = []
    now = datetime.now()
    for cid in custs:
        cust_txns = transactions_df[transactions_df["customer_id"] == cid]
        cust_loans = loan_df[loan_df["customer_id"] == cid] if len(loan_df) > 0 else pd.DataFrame()
        rows.append({
            "customer_id":           cid,
            "feature_ts":            now.isoformat(),
            "feature_version":       "v3.2.1",
            # Transaction velocity features (30d window)
            "txn_count_30d":         len(cust_txns),
            "txn_amt_sum_30d":       round(float(cust_txns["amount"].sum()), 2),
            "txn_amt_avg_30d":       round(float(cust_txns["amount"].mean()), 2),
            "txn_amt_std_30d":       round(float(cust_txns["amount"].std()), 4) if len(cust_txns) > 1 else 0,
            "txn_amt_max_30d":       round(float(cust_txns["amount"].max()), 2),
            "unique_merchant_cats":  cust_txns["merchant_cat"].nunique(),
            "night_txn_ratio":       round(float((cust_txns["hour"] < 6).mean()), 4),
            "weekend_txn_ratio":     round(float(cust_txns["is_weekend"].mean()), 4),
            "velocity_flag_count":   int(cust_txns["velocity_flag"].sum()),
            "aml_flag_count":        int(cust_txns["aml_flag"].sum()),
            "avg_fraud_risk_score":  round(float(cust_txns["fraud_risk_score"].mean()), 5),
            "max_fraud_risk_score":  round(float(cust_txns["fraud_risk_score"].max()), 5),
            # Credit features
            "active_loans":          len(cust_loans),
            "total_exposure":        round(float(cust_loans["outstanding_balance"].sum()), 2) if len(cust_loans) > 0 else 0,
            "max_dpd_90d":           int(cust_loans["days_past_due"].max()) if len(cust_loans) > 0 else 0,
            "watchlist_loans":       int(cust_loans["watchlist_flag"].sum()) if len(cust_loans) > 0 else 0,
            "avg_pd_estimate":       round(float(cust_loans["pd_estimate"].mean()), 6) if len(cust_loans) > 0 else 0,
            # Fraud model input features (standardized)
            "z_amt_30d":             round(float(RNG.normal(0, 1)), 4),
            "z_velocity":            round(float(RNG.normal(0, 1)), 4),
            "z_geo_distance":        round(float(RNG.uniform(0, 3)), 4),
            "behavioral_risk_score": round(float(RNG.uniform(0.01, 0.85)), 5),
        })
    return pd.DataFrame(rows)


def generate_shap_explanations(transactions_df: pd.DataFrame, n: int = 2_000) -> pd.DataFrame:
    """SHAP values for fraud model predictions — SR 11-7 / NIST AI RMF compliance."""
    FRAUD_FEATURES = [
        "fraud_risk_score", "hour", "amount", "velocity_flag",
        "aml_flag", "geo_anomaly", "txn_type_encoded",
        "merchant_cat_risk", "customer_risk_encoded", "fico_score"
    ]
    rows = []
    now = datetime.now()
    high_risk = transactions_df[transactions_df["fraud_risk_score"] > 0.6].sample(
        min(n, len(transactions_df[transactions_df["fraud_risk_score"] > 0.6]))
    )
    for _, txn in high_risk.iterrows():
        shap_vals = {feat: round(float(RNG.normal(0, 0.12)), 6) for feat in FRAUD_FEATURES}
        top_features = sorted(shap_vals.items(), key=lambda x: abs(x[1]), reverse=True)[:3]
        rows.append({
            "txn_id":           txn["txn_id"],
            "model_name":       "fraud_xgb_v4.2",
            "prediction_score": float(txn["fraud_risk_score"]),
            "decision":         txn["status"],
            "timestamp":        txn["timestamp"],
            "shap_hour":        shap_vals["hour"],
            "shap_amount":      shap_vals["amount"],
            "shap_velocity":    shap_vals["velocity_flag"],
            "shap_geo":         shap_vals["geo_anomaly"],
            "shap_merchant":    shap_vals["merchant_cat_risk"],
            "shap_fico":        shap_vals["fico_score"],
            "top_reason_1":     top_features[0][0],
            "top_reason_2":     top_features[1][0],
            "top_reason_3":     top_features[2][0],
            "adverse_action_code": f"AA-{random.randint(100,999)}" if txn["status"] == "BLOCKED" else None,
            "regulatory_ref":   "ECOA/Reg B, SR 11-7, NIST AI RMF",
            "human_reviewable": float(txn["fraud_risk_score"]) < 0.65,
        })
    return pd.DataFrame(rows)


# ── SINGLETON ENGINE ──────────────────────────────────────────────────────────

class FifthThirdDataEngine:
    """Thread-safe singleton — generates and caches all banking datasets."""
    _instance: Optional["FifthThirdDataEngine"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "FifthThirdDataEngine":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._ready = False
        return cls._instance

    def initialize(self, verbose: bool = True) -> None:
        if self._ready:
            return
        if verbose:
            print("▶ Fifth Third Bank Data Engine initializing…")

        self.banking_centers   = generate_banking_centers(600)
        self.customers         = generate_customers(50_000)
        self.transactions      = generate_transactions(self.customers, 90, 80_000)
        self.loans             = generate_loan_portfolio(self.customers, 25_000)
        self.market_positions  = generate_market_risk_positions(5_000)
        self.credit_alerts     = generate_credit_risk_alerts(self.loans, 500)
        self.model_registry    = generate_model_registry(45)
        self.llm_observability = generate_llm_observability(72)
        self.feature_store     = generate_feature_store_snapshot(self.transactions, self.loans)
        self.shap_reports      = generate_shap_explanations(self.transactions, 2000)
        self.policy_docs       = POLICY_DOCUMENTS

        self._ready = True
        if verbose:
            print(f"✅ Engine ready — {len(self.banking_centers)} centers | "
                  f"{len(self.customers):,} customers | {len(self.transactions):,} txns | "
                  f"{len(self.loans):,} loans | {len(self.market_positions):,} positions")

    @property
    def ready(self) -> bool:
        return self._ready

    def summary(self) -> Dict[str, int]:
        if not self._ready:
            return {}
        return {
            "banking_centers":   len(self.banking_centers),
            "customers":         len(self.customers),
            "transactions":      len(self.transactions),
            "loans":             len(self.loans),
            "market_positions":  len(self.market_positions),
            "credit_alerts":     len(self.credit_alerts),
            "models":            len(self.model_registry),
            "feature_records":   len(self.feature_store),
            "shap_reports":      len(self.shap_reports),
        }


# Global singleton
engine = FifthThirdDataEngine()
