## 1. Risk Context
**Risk:** MRDR cluster (MRDR-A, MRDR-B, MRDR-C) faces **critical Out-of-Stock (OOS) risk in Weeks W2–W4** in **Region X** due to a **sudden demand increase** after a major customer activation.  
**Constraints / Drivers:**
- **Line PU2 in C100 is fully loaded**, so standard throughput cannot absorb the demand spike.
- **RMPM availability is constrained** because inbound shipments are delayed.
- **MRDR-B is prioritized** because it supports a **key promotional event in Week W3**.

**Business objective:** Protect **Region X service** for MRDR-B in **W3**, while reducing OOS risk across W2–W4 with feasible operational actions.

---

## 2. Recommended Mitigation Scenarios
Directional decision-ready options (end-to-end bundled actions):

1. **Scenario 1 — “Re-prioritize + Transship + SKU Substitution”**  
2. **Scenario 2 — “Use Back-Up Line with Extra Shift + Prioritize Critical SKUs”**  
3. **Scenario 3 — “Rescheduling + Short-Term Labor + Stock Rebalancing”**

---

## 3. Scenario-wise Explanation
### Scenario 1: Re-prioritize + Transship + SKU Substitution
**What it does (end-to-end):**
- **PU2 re-prioritizes capacity** to prioritize **MRDR-B and MRDR-A in W2–W3**.
- **MRDR-C is deprioritized** and covered via **approved alternate SKU (MRDR-C-alt)**.
- **MRDR-B stock is transshipped from Region Y to Region X** to cover **W3 demand**.

---

### Scenario 2: Use Back-Up Line with Extra Shift + Prioritize Critical SKUs
**What it does (end-to-end):**
- **Activates back-up line PU3** at C100 specifically to produce **MRDR-B**.
- **Adds extra shift during W2–W4** to increase capacity.
- **PU2 focuses on MRDR-A and MRDR-C**, while **PU3 handles MRDR-B**.

---

### Scenario 3: Rescheduling + Short-Term Labor + Stock Rebalancing
**What it does (end-to-end):**
- **Reschedules non-critical SKUs from W2–W3 to W5–W6** to free capacity.
- Uses freed PU2 slots to make room for **MRDR-B and MRDR-A in W2–W4**.
- Uses **flex labor** to support extended hours on PU2 during W2–W4.
- **Slightly overproduces MRDR-C in W3–W4** to avoid later shortages.
- **Rebalances inventory across DCs** to align supply with projected demand timing.

---

## 4. Pros and Cons for each scenario

### Scenario 1 — Pros
- Strong focus on **W2–W3 prioritization** for **MRDR-B** (including transshipment support for W3).
- Uses **customer-approved SKU substitution** to keep MRDR-C demand covered.
- **Highest confidence among options that include transshipment**: mitigation probability **85%**.

### Scenario 1 — Cons
- **Service risk remains** for MRDR-C even with substitution (**projected service 90%**).
- Uses **transshipment**, which can be exposed to logistics and timing execution risk (especially with constrained inbound conditions).
- Includes **SKU substitution TO loss (€6K)** (commercial impact).

---

### Scenario 2 — Pros
- Direct capacity lift for the priority item: **PU3 dedicated to MRDR-B**.
- Avoids SKU substitution; MRDR-C and MRDR-A handled without alternate SKU reliance.
- Mitigation probability **89%** (higher than Scenario 1).

### Scenario 2 — Cons
- **SKU-level service impact is not fully provided**, making planner confidence less measurable for MRDR-A/MRDR-C.
- Requires **PU3 activation + extra shift** effort; execution risk if ramping is slower than expected.
- Total SC cost is relatively low (€16K), but service transparency is incomplete.

---

### Scenario 3 — Pros
- Highest mitigation probability **91%** and best overall projected service across the three SKUs:
  - MRDR-B **98%**, MRDR-A **96%**, MRDR-C **94%**.
- Avoids substitution; instead uses **capacity reallocation + labor + inventory tactics**.
- Includes inventory rebalance to reduce downstream mismatch.

### Scenario 3 — Cons
- Relies on **rescheduling non-critical demand** to **W5–W6**, which can create secondary pressure in later weeks.
- Requires coordination for DC inventory rebalancing; logistics must land cleanly to avoid shifting problems.
- Requires **flex labor** availability for W2–W4 extended operations.

---

## 5. KPI Impact for each scenario
(As provided in scenario details)

### Scenario 1 KPI Impact (Projected Service)
- **MRDR-B:** **98%**
- **MRDR-A:** **95%**
- **MRDR-C:** **90%** (through substitution)

**TO Saved:** **€220K**

---

### Scenario 2 KPI Impact
- **Exact SKU-level service percentages:** **Not provided**
- **TO Saved:** **€225K**

---

### Scenario 3 KPI Impact (Projected Service)
- **MRDR-B:** **98%**
- **MRDR-A:** **96%**
- **MRDR-C:** **94%**

**TO Saved:** **€235K**

---

## 6. Cost Impact for each scenario
(As provided)

### Scenario 1 Cost
- PU2 changeover cost: **€12K**
- Transshipment cost: **€8K**
- Substitution TO loss due to MRDR-C-alt: **€6K**
- **Total SC Cost:** **€36K**

---

### Scenario 2 Cost
- Extra shift labor and setup at PU3: **€16K**
- **Total SC Cost:** **€16K**

---

### Scenario 3 Cost
- Flex labor: **€10K**
- Stock rebalancing logistics: **€6K**
- **Total SC Cost:** **€20K**

---

## 7. Trade-offs for each scenario

### Scenario 1 Trade-offs
- **Lower MRDR-C service (90%)** in exchange for protecting **MRDR-B and MRDR-A in W2–W3**.
- **Higher cost (€36K)** driven by **transshipment + changeovers + substitution impact**.
- Can protect W3 via transshipment, but depends on transport execution.

### Scenario 2 Trade-offs
- Potentially strong service protection for **MRDR-B** (PU3 dedicated + extra shift), but **MRDR-A/MRDR-C service visibility is missing**.
- Lower cost than Scenario 1 (**€16K**) but execution depends on PU3 activation readiness and shift effectiveness.

### Scenario 3 Trade-offs
- Best overall balance of **service coverage and mitigation probability** (up to **91%**).
- Requires **rescheduling** non-critical demand to later weeks (risk of shifting constraints to **W5–W6**).
- Depends on **flex labor and DC rebalancing** execution quality.

---

## 8. Scenario Comparison Table

| Item | Scenario 1: Re-prioritize + Transship + SKU Substitution | Scenario 2: Use Back-Up Line with Extra Shift + Prioritize Critical SKUs | Scenario 3: Rescheduling + Short-Term Labor + Stock Rebalancing |
|---|---|---|---|
| Primary intent | Protect W2–W3 via PU2 priority + cover W3 via transship; substitute MRDR-C | Increase capacity using PU3 + extra shift; dedicate PU3 to MRDR-B | Free PU2 capacity by rescheduling; use flex labor; rebalance stock |
| Mitigation Probability | **85%** | **89%** | **91%** |
| MRDR-B projected service | **98%** | Not provided | **98%** |
| MRDR-A projected service | **95%** | Not provided | **96%** |
| MRDR-C projected service | **90%** (via substitution) | Not provided | **94%** |
| TO Saved | **€220K** | **€225K** | **€235K** |
| Total SC Cost | **€36K** | **€16K** | **€20K** |
| Key execution dependencies | Transshipment timing; substitution handling | PU3 activation ramp; extra shift delivery | Rescheduling accuracy; flex labor availability; DC rebalancing |

---

## 9. Final Recommendation
**Recommended scenario (directional): Scenario 3 — “Rescheduling + Short-Term Labor + Stock Rebalancing.”**  
**Why:** It delivers the **highest mitigation probability (91%)**, best overall projected service coverage (**MRDR-B 98%, MRDR-A 96%, MRDR-C 94%**), and the **highest TO saved (€235K)** with moderate cost (**€20K**).

**Important:** This recommendation is **directional** and should be **validated through Kinaxis planning simulation** before execution.

---

## 10. Planner Decision Guidance (What to do next)
1. **Run Kinaxis simulation** for **Scenario 3** across **W2–W6** to ensure:
   - OOS risk is eliminated specifically in **W2–W4 (Region X)**.
   - **Rescheduled demand** to **W5–W6** does not create a new constraint or service failure.
2. In parallel, prepare contingency assessment using:
   - **Scenario 2** if PU3 activation and extra shift are confirmed quickly and MRDR-B service is the critical single KPI.
   - **Scenario 1** only if substitution is required operationally and transshipment lanes are reliable, noting **MRDR-C service (90%)**.

---

## 11. Data Gaps / Assumptions
- **Scenario 2:** Exact SKU-level projected service percentages (for MRDR-A and MRDR-C) are **Not provided**.
- **All scenarios:** No explicit **week-by-week** service curve for each SKU in **W2 vs W3 vs W4** is provided—only projected service/TO summary.
- **Cost scope:** “Total SC Cost” reflects provided components only; broader indirect impacts (e.g., additional expediting beyond transshipment, overtime premiums beyond flex labor) are **Not provided**.
- **Mitigation Probability meaning:** Probability definition is not provided (e.g., model basis/time horizon), so it is treated as the scenario’s given confidence metric.
- **Operational feasibility assumptions:** PU3 activation (Scenario 2), flex labor capacity (Scenario 3), transshipment execution (Scenario 1), and substitution handling (Scenario 1) are assumed feasible per planning inputs—final confirmation should be included in Kinaxis validation.