"""Text for the unstructured documents (SOPs, past quality reports, manuals, RFQ).

Kept ASCII-only so the same text renders in PDF core fonts ("N-m" stands for newton-metres).
Each doc: (relative path without extension, body markdown).
"""

RFQ_EMAIL = """From: Somchai Wong <somchai.wong@luckybasket.example>
To: Mei Lin Tan <meilin.tan@cloudnine-fizz.example>
Date: Mon, 11 May 2026 08:12 +0800
Subject: RFQ LBM-RFQ-2026-031 - Lucky Basket Select Sparkling Water, Q3 2026
Attachments: LBM-RFQ-2026-031_Spec_Sheet.pdf

Hi Mei Lin,

Thanks again for the great run on Lucky Basket Select 1 L still water this year. We are
expanding Lucky Basket Select into sparkling water and would like Cloud Nine to quote the
launch volume. The spec sheet is attached. Highlights:

- 350 mL PET, 24-pack, four flavors: Lime, Grapefruit, Black Cherry and Unflavored
- 380,000 cases total, shipping 6 July through 25 September 2026
- Delivered to our Singapore (Jurong) and Shah Alam, Selangor distribution centers
- Please quote a price per case in USD and confirm you have the capacity

We need your response by Friday, 22 May so we can present to our merchandising team.

Our label agency is still finalizing artwork, and I will follow up with the forecast
split by flavor once our demand planning team signs off.

Best regards,
Somchai Wong
Category Manager, Private Brands - Beverages
Lucky Basket Mart
"""

RFQ_SPEC = """# Lucky Basket Mart - Private Brand Product Specification

**RFQ:** LBM-RFQ-2026-031
**Product:** Lucky Basket Select Sparkling Water
**Revision:** Draft 0.9 (11 May 2026)
**Supplier contact:** Mei Lin Tan, Cloud Nine Fizz Works

## 1. Product
| Field | Requirement |
|---|---|
| Product type | Carbonated flavored water, zero calorie, no sweetener |
| Flavors | Lime, Grapefruit, Black Cherry, Unflavored |
| Flavor source | Natural flavors from Lucky Basket-approved flavor houses |
| Carbonation | Sparkling. Level TBD with Lucky Basket R&D |
| Shelf life | 12 months from production |
| Code date | BEST BEFORE DD MMM YYYY + plant code + line + time (HH:MM) |
| Label language | English, plus Malay and Chinese on the back panel |

## 2. Packaging
| Field | Requirement |
|---|---|
| Primary | 350 mL clear PET bottle, 28 mm PCO1881 closure |
| Closure color | White |
| Label | Full wrap. Artwork in development with agency |
| Secondary | 24-count corrugate tray with shrink overwrap |
| Pallet | 1200 x 1000 mm pallet, stretch wrapped |

## 3. Volume and timing
| Field | Requirement |
|---|---|
| Total volume | 380,000 cases (24 x 350 mL) |
| Ship window | 6 July 2026 to 25 September 2026 |
| Ship-to | Singapore (Jurong) DC; Shah Alam, Selangor DC |
| Order cadence | Weekly purchase orders against the annual award |

## 4. Quality and compliance
- FSSC 22000 certification (or another GFSI-recognized scheme) required
- Halal certification required for all flavors
- Certificate of analysis per lot: CO2 volumes, fill height, closure removal torque, micro
- Lucky Basket quality audit before first production

## 5. Commercial
- Price per case in USD, valid through 31 December 2026
- Pricing basis: Ex-works (EXW) supplier plant preferred
- Payment terms per existing Lucky Basket supply agreement
"""

QUOTING_SOP = """# SOP-SALES-004 Quote Preparation Checklist

**Owner:** Commercial / Estimating. **Revision:** D (Jan 2026). **Applies to:** all co-pack quotes.

## 1. Purpose
Every quote that leaves Cloud Nine must be based on complete customer requirements. Missing
inputs are the main cause of margin loss on co-pack work. Before an estimate is released,
the estimator confirms each item below or lists it as an open question to the customer.

## 2. Required inputs
| # | Input | Why it matters |
|---|---|---|
| 1 | Product type and formula, including carbonation level in CO2 volumes for sparkling products | CO2 usage, fill speed and closure spec depend on it |
| 2 | Package format, closure and bottle spec | Line assignment and material cost |
| 3 | SKU list and forecast split by SKU | Sets the number of runs and changeovers |
| 4 | Ingredient supply: turnkey (Cloud Nine buys) or customer-supplied | Material cost and inventory risk |
| 5 | Label type (roll-fed, shrink sleeve, pressure-sensitive) and artwork approval date | Label cost and lead time (roll-fed labels 35 days from approved art) |
| 6 | Secondary packaging and pallet pattern (ti-hi, layers, slip sheets) | Packaging cost and freight density |
| 7 | Total volume, ship window and order cadence | Capacity plan |
| 8 | Freight terms (ex-works plant or delivered) and ship-to locations, including cross-border shipments | Price basis. Must be unambiguous |
| 9 | Quality and certification requirements (FSSC 22000, Halal) | Lab cost, audit readiness |
| 10 | Price validity, currency and payment terms | Commercial risk |

## 3. Conflicts
If two customer documents disagree (for example, the email says delivered and the spec says
ex-works), treat it as an open question. Do not pick one silently.

## 4. Before release
- Compare the estimate against actual costs on at least three similar past jobs. See EST-GL-002.
- Confirm line capacity for every week of the ship window.
- Quote letters list all assumptions and open questions.
- The estimator releases the quote. Margins below 14% need VP Commercial approval.
"""

ESTIMATING_GUIDE = """# EST-GL-002 Co-Pack Estimating Guidelines

**Owner:** Estimating. **Revision:** C (Mar 2025). **Currency:** USD.

## 1. Standard assumptions
| Driver | Standard | Notes |
|---|---|---|
| Line OEE | Line standard in the ERP line master | Lower OEE on sparkling multi-SKU runs has been observed. Review past jobs |
| Changeover time | 0.5 h per flavor change | Rinse-only changeovers. See SOP-PRD-021 for extended rinse cases |
| CO2 | 0.13 kg per case for 350 mL at standard carbonation | Includes recovery loss. Higher carbonation increases use |
| QA and lab | $0.04 per case | |

## 2. Margin guidance
| Customer segment | Target gross margin | Floor |
|---|---|---|
| Grocery private label | 16% to 20% | 14% (below needs VP approval) |
| Emerging brands | 22% to 28% | 18% |
| Club retail | 12% to 15% | 11% |

## 3. Similar-job review
Pull the actual-versus-estimate variance by cost bucket for similar past jobs (same
format, carbonated or not, similar SKU count and volume). If a bucket ran consistently over
estimate, adjust that driver and state the adjustment in the quote assumptions.

## 4. CO2 market note (added Mar 2025)
Food-grade CO2 contracts across Malaysia and Thailand carried supply surcharges through 2024
and 2025. Actual CO2 cost on carbonated jobs has run above standard. Check recent job actuals.
"""

CHANGEOVER_SOP = """# SOP-PRD-021 Flavor Changeover and Sanitation (PET lines)

**Owner:** Production / Quality. **Revision:** F (Aug 2024). **Applies to:** PEN-L3, PEN-L5, CHB-L2, BDG-L1.

## 1. Purpose
Prevent flavor carryover between products and meet allergen-free, Halal and sensory standards.

## 2. Changeover types
| Type | When | Duration (line down) |
|---|---|---|
| Rinse changeover | Between light flavors (citrus, berry, stone fruit) | 0.5 h |
| Extended rinse | Into or out of a high-carryover flavor: Black Cherry, Cola, Ginger | 1.25 h |
| Extended rinse | From any flavored product into unflavored water | 1.25 h |
| Full CIP | Weekly, or after any allergen product | Scheduled separately |

## 3. Sensory release
A triangle test is required after every extended rinse before the line is released.

## 4. Sequencing
Run unflavored water first in the cycle, then light flavors, then high-carryover flavors
last. Every cycle back to unflavored needs an extended rinse.

## 5. Change history
Rev F (Aug 2024): Black Cherry added to the high-carryover list after sensory failures on
job JOB-2024-0118. Extended rinse time raised from 1.0 h to 1.25 h.
"""

POST_JOB_REVIEW = """# Post-Job Review: JOB-2025-0207 Golden Pomelo Grocers Sparkling (350 mL, 4 SKUs)

**Date:** 14 Oct 2025. **Prepared by:** Estimating and Penang Operations.

## Summary
The job shipped on time but finished about {pjr_variance} percent over estimated cost per case.
Quoted margin was 17.5%. Realized margin was about {pjr_realized}%, below the floor for grocery
private label.

## Findings
1. Changeovers took longer than the 0.5 h estimating standard. Black Cherry and the cycle back
   to Unflavored required extended rinses per SOP-PRD-021, averaging about 0.9 h per change.
2. Line OEE on Line 3 averaged 0.67 against the 0.72 standard, mostly short stops from fill
   height rejects on carbonated product.
3. CO2 cost ran about {pjr_co2} percent above standard due to supplier surcharge.
4. Label waste at flavor changeovers ran about {pjr_label} percent above standard.
5. Bottles scrapped at changeovers and on fill-height rejects added about {pjr_preform} percent
   to preform cost.

## Actions
- Estimators to use SOP-PRD-021 changeover times on multi-flavor sparkling quotes. (Open)
- Review the OEE standard for sparkling multi-SKU runs. (Open)
"""

PAST_QUOTE = """# Quote Q-2025-044 - Golden Pomelo Grocers Sparkling Water

**Date:** 3 Mar 2025. **Estimator:** Mei Lin Tan. **Status:** Awarded (became JOB-2025-0207).

| Item | Value |
|---|---|
| Product | GPG Sparkling Water, 4 flavors (Lemon, Raspberry, Black Cherry, Unflavored) |
| Format | 350 mL PET, 24-pack |
| Volume | 310,000 cases |
| Line | PEN-L3 |
| Price | USD {pq_price} per case, ex-works Penang |
| Margin at quote | 17.5% |

## Assumptions
- Changeovers at 0.5 h each, 4 per week.
- Line 3 standard OEE 0.72.
- CO2 at standard 0.13 kg per case.
"""

QA_TORQUE_SOP = """# SOP-QA-012 Closure Removal Torque Check (Rotary Cappers)

**Owner:** Quality. **Revision:** E (Jun 2024).

## 1. Specification
28 mm PCO1881 CSD closures: removal torque 1.6 to 2.5 N-m, target 2.0 N-m.

## 2. Inline inspection
The inline torque audit station tests a sample from every head each hour. A head with more
than 1.0% rejects in an hour is flagged for operator review.

## 3. Reaction plan
1. Two consecutive flagged hours on the same head: stop and inspect the chuck insert and
   magnetic clutch on that head.
2. Low torque on one or two heads only points to head-level wear (chuck inserts, clutch).
   Low torque on all heads points to closure lot, cap feed, or turret speed.
3. Raise an NCR if the line reject rate exceeds 1.0% for a shift.
4. Do not compensate for low torque by changing clutch settings. Raise a maintenance work order.

## 4. Containment
Bottles that pass the inline check can still be marginal. If any head ran below 1.8 N-m mean
removal torque for an hour, hold all cases produced in those hours. Audit 32 bottles per pallet
for removal torque and CO2 volumes before release. Release pallets that pass; rework the rest.

## 5. Shifts
Shift A 06:00-14:00, shift B 14:00-22:00, shift C 22:00-06:00.
"""

NCR_2024_031 = """# NCR-2024-031 Low Removal Torque, PEN-L3 Capper Heads 4 and 9

**Date opened:** 18 Mar 2024. **Line:** PEN-L3. **Asset:** PEN-L3-CAP01 (Twistwell TW-18).

## Description
Inline torque audit flagged heads 4 and 9 for low removal torque (mean 1.49 N-m versus
2.0 N-m target) over two shifts. Line reject rate reached 1.4%. All other heads in spec.

## Containment
Held 2,140 cases. 100% torque check on held product, 1,912 cases released, 228 reworked.

## Linked CAPA
CAPA-2024-017.
"""

CAPA_2024_017 = """# CAPA-2024-017 Capper Chuck Insert Wear Causing Low Torque and Gearbox Load

**Opened:** 19 Mar 2024. **Closed:** 30 May 2024. **Owner:** Quality Engineering (Nguyen Thi Hoa).
**Asset:** PEN-L3-CAP01, Twistwell TW-18 rotary capper. **Related:** NCR-2024-031, WO-2024-0412.

## Problem
Low removal torque on two heads (4 and 9) while the other 16 heads stayed in spec.

## Root cause
Chuck inserts on heads 4 and 9 were worn past the 0.4 mm limit. Worn inserts slipped on the
closure, so the magnetic clutch did not reach set torque. Operators raised the clutch
setting on those heads to compensate, which raised load on the main turret gearbox. Gearbox
vibration rose about 60% over the following two weeks, and the output bearing showed early
outer-race wear at inspection (WO-2024-0412).

## Evidence
- Rejected closures from heads 4 and 9 showed circumferential slip marks on the knurls.
- Chuck insert ribs on heads 4 and 9 measured 0.55 mm and 0.61 mm wear (limit 0.4 mm).
- Closure lot changed the same week; the other 16 heads stayed in spec, so the lot was ruled out.

## Why it was not caught earlier
Chuck insert wear was only checked at the annual overhaul.

## Corrective actions
1. Replaced chuck inserts on all 18 heads. (Done)
2. Added a chuck insert wear check every 500 operating hours to PM plan PM-CAP-500H. (Done)
3. Operators may not adjust clutch torque on individual heads without a work order. (Done)
4. Added gearbox vibration to the weekly condition-monitoring route. (Done)

## Lessons learned
Head-specific low torque is an early warning for gearbox overload on the TW-18. Treat it
as a maintenance issue, not only a quality issue.
"""

NCR_2025_012 = """# NCR-2025-012 Label Skew, PEN-L2

**Date opened:** 9 Apr 2025. **Line:** PEN-L2.

Label skew on 1 L still water after a label roll splice. Labeler vacuum drum timing reset.
Closed with no CAPA. Not related to cappers.
"""

CAPA_2025_004 = """# CAPA-2025-004 Underfill on Sparkling Product, CHB-L2

**Opened:** 2 Feb 2025. **Closed:** 15 Apr 2025. **Asset:** CHB-L2 filler.

## Problem
Fill height below spec on 350 mL sparkling during warm-product runs (Chonburi hot season).

## Root cause
Product temperature above 4 C raised foaming at the fill valve.

## Corrective actions
Chiller setpoint lowered. Added product temperature interlock at 4 C.
"""

CAPPER_MANUAL = """# Twistwell TW-18 Rotary Capper - Service Manual (excerpt)

**Model:** TW-18 (18 heads). **Document:** TWM-TW18-SM Rev 7.
Twistwell Machines, Osaka, Japan. Fictional manual for demonstration.

## Section 3. Specifications
| Item | Value |
|---|---|
| Heads | 18 magnetic-clutch capping heads |
| Rated speed | up to 650 containers per minute |
| Main turret gearbox | GBX-TW18-02, 15:1 right-angle, output bearing 6312-2RS |
| Gearbox oil | ISO VG 220 synthetic, 3.2 L, change every 4,000 h |
| Normal gearbox vibration | below 2.8 mm/s RMS (alert 4.5, alarm 7.1) |
| Normal gearbox temperature | 45 to 60 C (alarm 75 C) |

## Section 5. Chuck inserts
Chuck inserts grip the closure. Wear limit is 0.4 mm on the grip ribs. Worn inserts slip,
so the closure is under-torqued. Do not raise clutch torque to compensate for worn inserts.
Higher clutch torque increases turret load and shortens gearbox and bearing life.

Slip marks: circumferential scuffing across the closure knurls, with flattened knurl tips,
means the chuck insert is slipping on the closure. A clean closure with sharp knurls means the
insert is gripping. Check the insert on any head that leaves slip marks.

## Section 7. Troubleshooting
| Symptom | Likely causes (most likely first) | Checks |
|---|---|---|
| Low torque on one or two heads | 1. Worn chuck insert. 2. Clutch magnet weak. 3. Head spindle bearing | Measure insert ribs. Check clutch setting against log |
| Low torque on all heads | 1. Closure lot change. 2. Turret speed too high. 3. Cap chute pressure | Check closure lot, speed setpoint |
| Rising gearbox vibration | 1. Output bearing wear (outer race). 2. Low or degraded oil. 3. Turret overload from clutch settings. 4. Misalignment after maintenance | Check bearing defect frequency band, oil level and condition, clutch settings on all heads |
| Gearbox temperature rising with vibration | 1. Bearing failure in progress. 2. Low oil | Stop at alarm. Inspect bearing |
| Gearbox seized or loud grinding | Bearing failure | Replace gearbox assembly GBX-TW18-02 or rebuild with bearing kit BRG-KIT-TW18 |

## Section 8. Gearbox replacement and rebuild
Replacement assembly GBX-TW18-02 fits all TW-18 serial numbers from 2019 onward. Swap time
with two technicians is about 4 hours, plus 1 hour alignment and test run.

Rebuild with bearing kit BRG-KIT-TW18: allow 1 hour to cool, then about 8 hours with two
technicians, plus 1 hour alignment and test run. Rebuild only if the gear teeth are undamaged.

## Section 9. Reading the magnetic drain plug
| Debris on the plug | Meaning | Action |
|---|---|---|
| Light grey film only | Normal wear | None |
| Fine grey paste, small bright flakes | Rolling-element bearing failure | Rebuild with bearing kit, or replace assembly |
| Large chips or broken tooth fragments | Gear tooth damage | Replace gearbox assembly. Do not rebuild |
| Milky oil | Water ingress | Change oil, find the leak |
"""

PURCHASING_POLICY = """# PUR-POL-003 Supplier Selection for Critical MRO Spares

**Owner:** Regional Procurement. **Revision:** B (Feb 2026).

## 1. Critical spares
Critical spares are parts whose failure stops a production line and whose OEM lead time is
over 14 days. Capper gearbox GBX-TW18-02 is a critical spare. Keep at least one in the region
at all times, held at any plant, so it can be transferred.

## 2. Who can supply
| Supplier status | Allowed for critical spares |
|---|---|
| Approved | Yes |
| Conditional | Only with written sign-off from Quality, and not as the only regional spare |
| Not qualified | No. Do not send RFQs. Emergency exceptions need VP Operations approval |

## 3. Selection
Among allowed bids, choose the lowest delivered cost (price + expedite + freight) that arrives
before the need date and offers at least 12 months warranty. Record the reason if a higher
bid is chosen.

## 4. Approvals
Buyers approve POs up to USD 25,000. Inter-plant transfers need the buyer and both plant
managers to be notified.
"""

TRANSFER_SOP = """# LOG-SOP-007 Inter-Plant Transfers of Spare Parts

**Owner:** Regional Logistics. **Revision:** A (Sep 2025).

| From | To | Mode | Door-to-door | Typical cost |
|---|---|---|---|---|
| Chonburi, TH (CHB) | Penang, MY (PEN) | Truck via Sadao / Bukit Kayu Hitam border | 28 hours including customs | USD 850 |
| Binh Duong, VN (BDG) | Penang, MY (PEN) | Air freight via Ho Chi Minh City | 48 hours including customs | USD 1,400 |

Raise the transfer in the ERP before the truck is booked. Customs paperwork (temporary export
under the ASEAN trade agreement) is prepared by the sending plant.
"""

PM_PLAN = """# PM-CAP-500H Capper 500-Hour Preventive Maintenance, PEN-L3-CAP01

**Added by:** CAPA-2024-017 (May 2024).

| Task | Interval |
|---|---|
| Measure chuck insert ribs on all 18 heads, replace above 0.4 mm wear | 500 h |
| Verify clutch torque settings against the setting log | 500 h |
| Gearbox oil level and condition | 500 h |
| Gearbox vibration reading | Weekly route |
"""

# path (relative to docs/), body. Bodies with {placeholders} are filled from job data.
KB_DOCS = [
    ("sales/SOP-SALES-004_Quote_Preparation_Checklist", QUOTING_SOP),
    ("sales/EST-GL-002_Estimating_Guidelines", ESTIMATING_GUIDE),
    ("sales/Q-2025-044_GPG_Sparkling_Quote", PAST_QUOTE),
    ("sales/PJR-2025-0207_Post_Job_Review", POST_JOB_REVIEW),
    ("production/SOP-PRD-021_Flavor_Changeover", CHANGEOVER_SOP),
    ("quality/SOP-QA-012_Closure_Torque", QA_TORQUE_SOP),
    ("quality/NCR-2024-031", NCR_2024_031),
    ("quality/CAPA-2024-017", CAPA_2024_017),
    ("quality/NCR-2025-012", NCR_2025_012),
    ("quality/CAPA-2025-004", CAPA_2025_004),
    ("maintenance/TWM-TW18-SM_Twistwell_TW18_Service_Manual", CAPPER_MANUAL),
    ("maintenance/PM-CAP-500H", PM_PLAN),
    ("purchasing/PUR-POL-003_Critical_Spares_Supplier_Selection", PURCHASING_POLICY),
    ("purchasing/LOG-SOP-007_Inter_Plant_Transfers", TRANSFER_SOP),
]
