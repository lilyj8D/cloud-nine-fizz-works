"""Cloud Nine Fizz Works: single source of truth for the demo storyline.

Every episode reads data produced from these constants, so names, dates, SKUs,
part numbers and planted signals stay consistent across the series.
All companies, people and products here are fictional. Money is in USD.
"""

SEED = 20260511

COMPANY = {
    "name": "Cloud Nine Fizz Works",
    "short": "Cloud Nine",
    "hq": "Singapore",
    "revenue_usd_m": 420,
}

PLANTS = [
    {"plant_id": "PEN", "name": "Penang, Malaysia (Batu Kawan)", "lines": 5},
    {"plant_id": "CHB", "name": "Chonburi, Thailand", "lines": 5},
    {"plant_id": "BDG", "name": "Binh Duong, Vietnam", "lines": 4},
]

# Lines. rated_bpm = bottles per minute at nameplate. Labor and overhead in USD per hour.
LINES = [
    # line_id, plant, formats (pipe-separated), rated_bpm, standard_oee, crew, labor_rate_hr, overhead_rate_hr
    ("PEN-L1", "PEN", "PET1L-12", 300, 0.74, 6, 7.5, 290.0),
    ("PEN-L2", "PEN", "PET1L-12|PET500-24", 400, 0.73, 6, 7.5, 300.0),
    ("PEN-L3", "PEN", "PET350-24|PET500-24", 600, 0.72, 7, 7.5, 360.0),
    ("PEN-L4", "PEN", "PET450-12|COLDBREW330-12", 350, 0.70, 7, 7.5, 330.0),
    ("PEN-L5", "PEN", "PET350-24", 450, 0.70, 7, 7.5, 340.0),
    ("CHB-L2", "CHB", "PET350-24|PET500-24", 600, 0.73, 7, 6.0, 350.0),
    ("BDG-L1", "BDG", "PET1L-12|PET350-24", 400, 0.71, 6, 4.0, 280.0),
]

FORMATS = {
    "PET350-24": {"desc": "350 mL PET, 24-pack tray + shrink", "units_per_case": 24},
    "PET500-24": {"desc": "500 mL PET, 24-pack", "units_per_case": 24},
    "PET1L-12": {"desc": "1 L PET, 12-pack", "units_per_case": 12},
    "PET450-12": {"desc": "450 mL PET, 12-pack", "units_per_case": 12},
    "COLDBREW330-12": {"desc": "330 mL PET cold brew, 12-pack", "units_per_case": 12},
}

# Current (May 2026) material standard costs for the 350 mL 24-pack sparkling format at Penang.
# item_id, description, bucket, uom, unit_cost, qty_per_case, supplier_id, lead_time_days
MATERIALS_PET350_24 = [
    ("PRE-22G-CLR", "PET preform 22 g clear, 28 mm PCO1881", "preform", "each", 0.052, 24, "SUP-PEBBLE", 21),
    ("CAP-28-1881-W", "28 mm PCO1881 closure, white, CSD-rated", "closure", "each", 0.0115, 24, "SUP-SNAPCAP", 28),
    ("LBL-RF-350ML", "Roll-fed BOPP wrap label, 350 mL", "label", "each", 0.0095, 24, "SUP-STICKYPANDA", 35),
    ("FLV-NAT-BLEND", "Natural flavor, blended average across SKUs", "ingredients", "case", 0.150, 1, "SUP-FRUITLANTERN", 30),
    ("H2O-TREAT", "Water treatment and filtration", "ingredients", "case", 0.020, 1, "INTERNAL", 0),
    ("CO2-FG", "Food-grade CO2 (incl. recovery loss)", "co2", "kg", 0.320, 0.13, "SUP-BUBBLEGAS", 7),
    ("TRAY-24-350ML", "Corrugate tray, 24 x 350 mL", "packaging", "each", 0.210, 1, "SUP-CARDBOARD", 14),
    ("SHRINK-24", "Shrink film, 24-pack", "packaging", "case", 0.070, 1, "SUP-CARDBOARD", 14),
    ("PALLET-STRETCH", "Pallet, stretch wrap and slip sheet (per case share)", "packaging", "case", 0.050, 1, "SUP-CARDBOARD", 14),
]

QA_COST_PER_CASE = 0.04
STANDARD_CHANGEOVER_HRS = 0.5        # what estimators have historically assumed per flavor change
HIGH_CARRYOVER_CHANGEOVER_HRS = 1.25  # what SOP-PRD-021 actually requires for cherry, cola, ginger
HIGH_CARRYOVER_FLAVORS = ["Black Cherry", "Cola", "Ginger"]

CUSTOMERS = [
    # customer_id, name, segment, hq, payment_terms, since, notes
    ("CUS-LBM", "Lucky Basket Mart", "Grocery private label", "Singapore", "Net 45", 2023,
     "Existing customer for 1 L still water (Lucky Basket Select). First sparkling RFQ."),
    ("CUS-ZEN", "Zen Fizz", "Emerging brand", "Kuala Lumpur, MY", "Net 30", 2022, "Functional sparkling, 350 mL PET."),
    ("CUS-MMC", "Morning Mochi Coffee", "Emerging brand", "Bangkok, TH", "Net 30", 2024, "Cold brew, 330 mL PET."),
    ("CUS-GPG", "Golden Pomelo Grocers", "Grocery private label", "Penang, MY", "Net 45", 2021, "Private label sparkling and still."),
    ("CUS-CCC", "Coconut Cove Club Stores", "Club retail private label", "Johor Bahru, MY", "Net 60", 2020, "High-volume single-SKU still water."),
    ("CUS-SSP", "Sunny Spritz", "Emerging brand", "Ho Chi Minh City, VN", "Net 30", 2023, "Flavored sparkling, 4-6 SKUs per run."),
    ("CUS-TPL", "Teapot Lane Foodservice", "Foodservice", "Singapore", "Net 45", 2022, "500 mL still for foodservice."),
]

SUPPLIERS = [
    # supplier_id, name, category, location, approved, otd_pct_12m, quality_ppm_12m
    ("SUP-PEBBLE", "Pebble Preforms", "Preforms", "Penang, MY", "Approved", 97.1, 120),
    ("SUP-SNAPCAP", "Snapcap Closures", "Closures", "Johor, MY", "Approved", 95.4, 310),
    ("SUP-LITTLELID", "Little Lid Co.", "Closures", "Ho Chi Minh City, VN", "Approved", 91.8, 540),
    ("SUP-STICKYPANDA", "Sticky Panda Labels", "Labels", "Bangkok, TH", "Approved", 96.2, 90),
    ("SUP-FRUITLANTERN", "Fruit Lantern Flavors", "Flavors", "Singapore", "Approved", 98.5, 40),
    ("SUP-BUBBLEGAS", "Bubblegas Supply", "CO2", "Penang, MY", "Approved", 93.0, 0),
    ("SUP-CARDBOARD", "Cardboard Kingdom", "Corrugate and film", "Kedah, MY", "Approved", 96.8, 150),
    # Episode 3: gearbox sourcing
    ("SUP-TWISTWELL", "Twistwell Machines (OEM)", "Capper OEM parts", "Osaka, JP", "Approved", 88.5, 60),
    ("SUP-GEARGARDEN", "Gear Garden Parts", "Gearboxes and bearings", "Kuala Lumpur, MY", "Approved", 94.2, 210),
    ("SUP-SPINDOC", "Spin Doctor Rebuilds", "Gearbox rebuild", "Penang, MY", "Conditional", 90.1, 450),
    ("SUP-QUICKBOLT", "Quickbolt Drives", "Gearboxes", "Batam, ID", "Not qualified", None, None),
]

# ---- People ----
PEOPLE = {
    "estimator": "Mei Lin Tan",
    "estimator_2": "Rahul Menon",
    "quality_engineer": "Kenji Sato",
    "technician": "Arif Rahman",
    "buyer": "Ji-woo Park",
    "plant_manager": "Priya Nair",
    "past_quality_engineer": "Nguyen Thi Hoa",
    "customer_contact": "Somchai Wong",
}

# ---- Episode 1: the RFQ ----
RFQ = {
    "rfq_id": "LBM-RFQ-2026-031",
    "customer_id": "CUS-LBM",
    "received": "2026-05-11 08:12",
    "response_due": "2026-05-22",
    "from_name": PEOPLE["customer_contact"],
    "from_title": "Category Manager, Private Brands - Beverages",
    "from_email": "somchai.wong@luckybasket.example",
    "to_name": PEOPLE["estimator"],
    "to_email": "meilin.tan@cloudnine-fizz.example",
    "product": "Lucky Basket Select Sparkling Water",
    "format_code": "PET350-24",
    "flavors": ["Lime", "Grapefruit", "Black Cherry", "Unflavored"],
    "cases": 380000,
    "ship_window": ("2026-07-06", "2026-09-25"),
    "dcs": ["Singapore (Jurong) DC", "Shah Alam, Selangor DC"],
    "target_price_hint": None,
}

# Production weeks that would serve the Q3 ship window (week_start Mondays).
Q3_WEEKS = [
    "2026-06-29", "2026-07-06", "2026-07-13", "2026-07-20", "2026-07-27",
    "2026-08-03", "2026-08-10", "2026-08-17", "2026-08-24", "2026-08-31",
    "2026-09-07", "2026-09-14", "2026-09-21",
]

# ---- Episodes 2-4: the bad week at Penang Line 3 ----
DEMO_WEEK = ("2026-05-11", "2026-05-15")
CAPPER = {
    "asset_id": "PEN-L3-CAP01",
    "model": "Twistwell TW-18 rotary capper (18 heads)",
    "serial": "TW18-24-0457",
    "gearbox_part": "GBX-TW18-02",
    "gearbox_desc": "TW-18 main turret gearbox, 15:1 right-angle",
}
CAPPER_LIMITS = {                  # from the TW-18 service manual, section 3
    "vib_normal_max": 2.8, "vib_alert": 4.5, "vib_alarm": 7.1,   # mm/s RMS
    "temp_normal_max": 60.0, "temp_alarm": 75.0,                 # deg C
}
TORQUE_TARGET_NM = 2.0             # closure removal torque target, N·m (spec 1.6-2.5)
TORQUE_SPEC_NM = (1.6, 2.5)
TORQUE_MARGINAL_NM = 1.8           # SOP-QA-012 section 4: below this hourly mean, hold product
CASES_PER_PALLET = 96
AUDIT_BOTTLES_PER_PALLET = 32
DRIFT_HEADS = [7, 12]              # chuck inserts wearing on these heads
DRIFT_START = "2026-05-12 06:00"   # Tuesday, first shift
FAILURE_TIME = "2026-05-14 14:20"  # Thursday
RESTART_TIME = "2026-05-15 01:50"  # Friday (11.5 h down)
PAST_CAPA_ID = "CAPA-2024-017"     # the case nobody remembers

# ---- Episode 2: the investigation happens Thursday morning, before the breakdown ----
EP2_AS_OF = "2026-05-14 09:00"     # "now" for Kenji; data after this is hidden from Ep 2 tools
NEW_NCR_ID = "NCR-2026-019"
NEW_CAPA_ID = "CAPA-2026-008"
PLANNED_STOP = "2026-05-14 16:00"  # next shift change, when maintenance could inspect
# Closure lots loaded on Line 3. The Monday lot change is a red herring.
CLOSURE_LOTS = [
    # lot_id, item_id, supplier_id, loaded_at, supplier CoA removal torque note
    ("SNP-26-1182", "CAP-28-1881-W", "SUP-SNAPCAP", "2026-05-09 07:00", "CoA in spec"),
    ("SNP-26-1190", "CAP-28-1881-W", "SUP-SNAPCAP", "2026-05-11 18:30", "CoA in spec"),
]
# Inspection photos: photo_id, head, taken_at, condition
PHOTOS = [
    ("QA-PH-0513-H07", 7, "2026-05-13 14:05", "worn"),
    ("QA-PH-0513-H12", 12, "2026-05-13 14:07", "worn"),
    ("QA-PH-0513-H03", 3, "2026-05-13 14:09", "good"),
]

# ---- Episode 3: the line is down. Act 1 Thursday 14:35, act 2 Friday 10:00 ----
EP3_AS_OF = "2026-05-14 14:35"     # 15 minutes after the drive trip
EP3_BIDS_AT = "2026-05-15 10:00"   # supplier bids are back
BREAKDOWN_WO = "WO-2026-0611"
DRAIN_PHOTO = ("MT-PH-0514-DRAIN", "2026-05-14 14:30")
LINE3_CASES_PER_HOUR = 1080        # planned rate (25,920 cases per 24 h day)
SATURDAY_SHIFT_HOURS = 8
LUCKY_BASKET_PROD_START = "2026-06-29"

# Repair durations (TW-18 service manual, section 8)
REPAIR = {"cooldown_h": 1.0, "bearing_rebuild_h": 8.0, "gearbox_swap_h": 4.0,
          "align_test_h": 1.0, "chuck_inserts_h": 0.5}
# Inter-plant transfers to Penang (LOG-SOP-007)
TRANSFERS = {"CHB": {"mode": "Truck via Sadao / Bukit Kayu Hitam border", "hours": 28, "cost_usd": 850},
             "BDG": {"mode": "Air freight via Ho Chi Minh City", "hours": 48, "cost_usd": 1400}}

# ---- Episode 4: the plant manager's weekly report, Friday evening ----
EP4_AS_OF = "2026-05-15 22:30"
REPORT_WEEK = ("2026-05-11", "2026-05-15")
BASELINE_WEEKS = ("2026-04-13", "2026-05-08")    # four normal weeks for comparison
COSTS = {                                         # finance standards used in the weekly report (USD)
    "overtime_multiplier": 1.5,
    "technician_rate_hr": 12.0, "technicians_on_repair": 2, "repair_labor_hours": 11.5,
    "qa_rate_hr": 9.0, "qa_audit_bottles_per_hour": 60,
    "rework_per_case": 0.35,
}
# What happened after Episodes 1-3, as recorded in the plant's action register.
# action_id, source, description, owner, status, due, cost_usd, updated_at
ACTION_REGISTER = [
    ("ACT-0511-01", "Q-LBM-RFQ-2026-031", "Lucky Basket sparkling quote released with 5 open questions; customer reply due", "Mei Lin Tan", "Waiting on customer", "2026-05-22", None, "2026-05-11 17:20"),
    ("ACT-0514-01", "CAPA-2026-008", "NCR-2026-019 / CAPA-2026-008 signed: worn chuck inserts on heads 7 and 12", "Kenji Sato", "Signed", "2026-05-14", None, "2026-05-14 10:15"),
    ("ACT-0514-02", "CAPA-2026-008", "Corrective: replace chuck inserts on all 18 heads at next planned stop (heads 7 and 12 done during repair)", "Maintenance lead", "In progress", "2026-05-22", None, "2026-05-15 02:00"),
    ("ACT-0514-03", "CAPA-2026-008", "Preventive: lock clutch settings; no change without a work order", "Production manager", "Done", "2026-05-15", None, "2026-05-15 08:00"),
    ("ACT-0514-04", "CAPA-2026-008", "Preventive: PM-CAP-500H cannot be deferred without plant manager approval", "Priya Nair", "Open", "2026-05-29", None, "2026-05-14 10:15"),
    ("ACT-0514-05", "NCR-2026-019", "Hold and audit 342 pallets (32,820 cases) from Tue 20:00 to Thu 09:00", "QA supervisor", "Done: 318 released, 24 reworked", "2026-05-15", None, "2026-05-15 20:40"),
    ("ACT-0514-06", "WO-2026-0611", "Rebuild gearbox in place with bearing kit; new chuck inserts heads 7 and 12; reset clutches", "Arif Rahman", "Closed: restarted 01:50 Fri", "2026-05-15", None, "2026-05-15 01:50"),
    ("ACT-0514-07", "WO-2026-0611", "PM-CAP-500H completed during the repair (was deferred since 20 Apr)", "Arif Rahman", "Closed", "2026-05-15", None, "2026-05-15 01:50"),
    ("ACT-0515-01", "TR-26-0147", "Transfer spare gearbox Chonburi to Penang (standby)", "Ji-woo Park", "Received 19:10 Fri", "2026-05-15", 850, "2026-05-15 19:10"),
    ("ACT-0515-02", "PO-26-04512", "New gearbox from Gear Garden Parts to restore Chonburi's spare", "Ji-woo Park", "Ordered", "2026-05-22", 17750, "2026-05-15 10:40"),
    ("ACT-0515-03", "WO-2026-0611", "Saturday recovery shifts on Line 3 (2 x 8 h) proposed by production", "Priya Nair", "Needs decision", "2026-05-16", None, "2026-05-15 11:00"),
]

# Supplier bids for one GBX-TW18-02 gearbox, received after the RFQ is sent.
# bid_id, supplier_id, offer, price, expedite, freight, lead_days, warranty_months, ship_to
SUPPLIER_BIDS = [
    ("BID-0515-01", "SUP-TWISTWELL", "New OEM gearbox assembly", 18400, 0, 950, 42, 12, "CHB"),
    ("BID-0515-02", "SUP-GEARGARDEN", "New equivalent gearbox, expedited", 16900, 600, 250, 7, 12, "CHB"),
    ("BID-0515-03", "SUP-SPINDOC", "Rebuild of the failed PEN-L3 gearbox core", 7800, 0, 0, 5, 3, "PEN"),
]
