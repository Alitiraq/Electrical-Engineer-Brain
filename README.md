# AI-Powered Electrical Engineering Toolkit - IEC Standards

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Standards](https://img.shields.io/badge/Standards-IEC%2060364%20%7C%20IEC%2060228-005A9C?style=for-the-badge)
![Dependencies](https://img.shields.io/badge/Dependencies-Zero%20External-2EA44F?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active%20Development-F59E0B?style=for-the-badge)

> **A precision-engineered, zero-dependency Python toolkit built for electrical design engineers to automate low-voltage (LV) calculations, verify strict IEC compliance, and produce construction-ready technical reports.**

---

## Table of Contents

- [About the Engineer](#about-the-engineer)
- [Core Module: Cable Sizing & Technical Compliance Engine](#core-module-cable-sizing--technical-compliance-engine)
  - [1. Full Load Current ($I_b$) Calculation](#1-full-load-current-i_b-calculation)
  - [2. Voltage Drop Verification & IEC Compliance](#2-voltage-drop-verification--iec-compliance)
  - [3. Technical Compliance Report Generation](#3-technical-compliance-report-generation)
- [Table of Applicable IEC Standards](#table-of-applicable-iec-standards)
- [Quick Start & Usage](#quick-start--usage)
- [Sample Output — Damac Hills Baghdad](#sample-output--damac-hills-baghdad)
- [Repository Structure](#repository-structure)
- [Development Roadmap](#development-roadmap)
- [Engineering Disclaimer](#engineering-disclaimer)

---

## About the Engineer

**Eng. Ali Tariq Yousif — Electrical Engineer**

This repository serves as an evolving engineering brain and digital design workbench created by **Eng. Ali Tariq Yousif** to bridge rigorous international electrical standards (**IEC**) with clean, reproducible **Python** automation. Every module is designed for real-world consulting, site verification, and high-ambient-temperature power distribution environments (such as Iraq and the wider Middle East), turning repetitive design-sheet checks into reliable, auditable workflows.

- **GitHub:** [@Alitiraq](https://github.com/Alitiraq)
- **Repository:** [Electrical-Engineer-Brain](https://github.com/Alitiraq/Electrical-Engineer-Brain)

---

## Core Module: Cable Sizing & Technical Compliance Engine

The flagship module, [`cable_calculator.py`](cable_calculator.py), implements the complete three-phase balanced low-voltage cable sizing workflow in pure Python 3 with full type annotations, structured dataclasses, and built-in IEC Annex B reference tables.

### 1. Full Load Current ($I_b$) Calculation

Computes the three-phase design current from active power, line-to-line voltage, power factor, and equipment efficiency:

$$I_b = \frac{P \times 1000}{\sqrt{3} \times V_L \times \cos\phi \times \eta}$$

- Supports both general distribution feeders ($\eta = 1.00$) and motor loads ($\eta < 1.00$).
- Automatically selects the next standard protective device rating ($I_n$) from `IEC 60898` / `IEC 60947-2` (`6 A` to `1250 A`) satisfying $I_b \le I_n$ (with configurable `design_margin`).
- Supports **Copper** (`1.5–300 mm²`) and **Aluminium** (`16–300 mm²`) stranded Class 2 conductors with **XLPE (90°C)** or **PVC (70°C)** insulation.

### 2. Voltage Drop Verification & IEC Compliance

Enforces both thermal current-carrying capacity and permissible voltage drop criteria, selecting the more conservative cross-sectional area:

1. **Derating & Ampacity Sizing (`IEC 60364-5-52` & `IEC 60364-4-43`):**
   - Applies ambient temperature correction ($C_t$) with **linear interpolation** for intermediate temperatures (reference: 30°C in air, 20°C in ground).
   - Applies grouping factors ($C_g$) for bunched/grouped circuits and soil thermal resistivity correction ($C_s$) for buried installations (`D1` / `D2`).
   - Computes the minimum required tabulated ampacity:
     $$I_{t,\text{req}} = \frac{I_n}{C_t \times C_g \times C_s}$$
   - Verifies full overload coordination: $I_b \le I_n \le I_z$.
2. **Operating Resistance & Voltage Drop (`IEC 60228` & `IEC 60364-5-52 Annex G`):**
   - Corrects IEC 60228 Class 2 maximum DC resistance at 20°C to maximum continuous conductor operating temperature (70°C for PVC, 90°C for XLPE):
     $$R_T = R_{20} \cdot \left[1 + \alpha_{20}(T - 20)\right]$$
   - Evaluates balanced three-phase voltage drop against the **3.0% default design limit** (configurable):
     $$\Delta V = \sqrt{3} \times I_b \times L_{\text{km}} \times \left(R_T \cos\phi + X \sin\phi\right), \qquad \Delta V\% = \frac{\Delta V}{V_L} \times 100$$
   - Scales nominal reactance ($X = 0.08\ \Omega/\text{km}$ at 50 Hz) linearly when configured for 60 Hz networks.
3. **Thermal Power Loss Assessment:**
   - Reports total three-phase resistive losses ($P_{\text{loss}} = 3 I_b^2 R_T L_{\text{km}}$) in watts and as a percentage of load power.
   - Flags warnings when single-core/multicore runs exceed `300 mm²` (parallel cables recommended) or when conductor size is $\ge 150\ \text{mm}^2$ (review manufacturer AC resistance and short-circuit withstand).

### 3. Technical Compliance Report Generation

After computing the governing cable size, the engine produces a formatted **Technical Compliance Report** ready for design submittals and consultant review:

- **Project & Engineer Block:** Project title, lead designer attribution, issue timestamp, and governing IEC references.
- **Design Parameters Summary:** Load power, system voltage/frequency, power factor, efficiency, route length, conductor material, insulation, installation method, ambient temperature, total derating factor, and allowable vs. calculated voltage drop.
- **Result & Recommendation:** Recommended cable size, circuit breaker rating (`MCB / MCCB`), tabulated vs. derated ampacity, overload coordination verification ($I_b \le I_n \le I_z$), governing criterion, $I^2R$ losses, and overall pass/review status.
- **Resilient Auto-Export (`Cable_Report.txt`):** Automatically writes the UTF-8 report to `Cable_Report.txt` in the current working directory using `Path.cwd()` (zero reliance on `__file__`), wrapped in `try...except` so it operates seamlessly even in mobile Python apps or read-only online runners.

---

## Table of Applicable IEC Standards

| Standard | Table / Clause | Engineering Scope | Implementation in `cable_calculator.py` |
| :--- | :--- | :--- | :--- |
| **IEC 60364-5-52** | `Table B.52.4` | Current-carrying capacities ($I_t$) — PVC (70°C), 3 loaded conductors | Reference Methods `B1`, `C`, `D1`, `D2` for Cu & Al |
| **IEC 60364-5-52** | `Table B.52.5` | Current-carrying capacities ($I_t$) — XLPE/EPR (90°C), 3 loaded conductors | Reference Methods `B1`, `C`, `D1`, `D2` for Cu & Al |
| **IEC 60364-5-52** | `Table B.52.14` | Ambient air temperature correction factor ($C_t$, ref. 30°C) | PVC (10–60°C) & XLPE (10–80°C) with linear interpolation |
| **IEC 60364-5-52** | `Table B.52.15` | Ambient ground temperature correction factor ($C_t$, ref. 20°C) | Buried ducts/direct burial (`D1`/`D2`) with interpolation |
| **IEC 60364-5-52** | `Table B.52.16` | Soil thermal resistivity correction factor ($C_s$, ref. 2.5 K·m/W) | Applied automatically for `D1`/`D2` (0.5–3.0 K·m/W) |
| **IEC 60364-5-52** | `Table B.52.17` | Grouping factor ($C_g$) for circuits in air / enclosures | Conservative lookup for 1–20 circuits |
| **IEC 60364-5-52** | `Table B.52.20` | Grouping factor ($C_g$) for buried touching circuits | Conservative lookup for 1–6 circuits |
| **IEC 60364-5-52** | `Clause 525 / Annex G (G.52.1)` | Permissible voltage drop verification | Balanced 3-phase AC drop check ($\Delta V\% \le 3.0\%$ default) |
| **IEC 60364-4-43** | `Clause 433.1` | Protection against overload current | Automated coordination check ($I_b \le I_n \le I_z$) |
| **IEC 60228** | `Class 2 Stranded` | Standard cross-sections & max DC resistance at 20°C ($R_{20}$) | Cu (`1.5–300 mm²`) & Al (`16–300 mm²`), corrected to $T_{\max}$ |
| **IEC 60898 / IEC 60947-2** | Standard Ratings | Preferred MCB / MCCB rated currents ($I_n$) | Standard series from `6 A` to `1250 A` |

---

## Quick Start & Usage

No third-party packages are required — only **Python 3.8+**.

```bash
git clone https://github.com/Alitiraq/Electrical-Engineer-Brain.git
cd Electrical-Engineer-Brain
```

### 1. Interactive Console Mode (Default)

```bash
python3 cable_calculator.py
```

The CLI guides you through:
- Load active power (`kW`)
- Cable route length (`m`)
- Conductor material (accepts English, Arabic, or numeric choice: `1`/`copper`/`نحاس`, `2`/`aluminium`/`ألمنيوم`)
- Optional project name (defaults smoothly on `Enter`)

It then prints the step-by-step engineering calculation sheet, renders the **Technical Compliance Report**, and automatically exports **`Cable_Report.txt`**.

### 2. Run Built-In Worked Examples

```bash
python3 cable_calculator.py --examples
```

Runs three pre-configured scenarios demonstrating voltage-drop governing, ampacity governing, and underground aluminium cable sizing.

### 3. Import as a Python Module

```python
from cable_calculator import (
    select_cable_size,
    build_technical_compliance_report,
    save_compliance_report,
)

result = select_cable_size(
    power_kw=55.0,
    length_m=90.0,
    voltage_v=400.0,
    power_factor=0.85,
    material="copper",
    insulation="XLPE",
    installation_method="C",
    ambient_temp_c=40.0,
    num_circuits=1,
    max_voltage_drop_pct=3.0,
)

report = build_technical_compliance_report(result, project_name="Damac Hills Baghdad")
print(report)
save_compliance_report(report)
```

---

## Sample Output — Damac Hills Baghdad

The following output was generated directly by running `cable_calculator.py` for a **55 kW, 90 m Copper XLPE** three-phase feeder at **40°C ambient temperature** for **Damac Hills Baghdad**:

| Parameter | Value | Status |
| :--- | :--- | :---: |
| **Project** | `Damac Hills Baghdad` | — |
| **Full Load Current ($I_b$)** | `93.39 A` | — |
| **Circuit Breaker Rating ($I_n$)** | `100 A` (MCB / MCCB — 3P/4P) | — |
| **Cable Cross-Section** | **`35 mm²`** (Copper / XLPE, Method C) | **Pass** |
| **Ampacity Check ($I_b \le I_n \le I_z$)** | `93.39 A ≤ 100 A ≤ 133.77 A` ($C_t = 0.910$) | **Pass** |
| **Voltage Drop ($\Delta V \le 3.0\%$)** | `8.88 V (2.22%)` — *Governing Criterion* | **Pass** |
| **Resistive Power Loss ($I^2R$)** | `1573.6 W (2.86% of load)` | — |

<details open>
<summary><strong>Verbatim Generated Report (<code>Cable_Report.txt</code>)</strong></summary>

```text
╔══════════════════════════════════════════════════════════════════════════╗
║              تقرير مطابقة فني — Technical Compliance Report              ║
║           نظام توزيع ثلاثي الأطوار (3-Phase LV) وفق معايير IEC           ║
╠══════════════════════════════════════════════════════════════════════════╣
║ أولاً: بيانات المشروع والجهة المصممة                                     ║
╚══════════════════════════════════════════════════════════════════════════╝
  • اسم المشروع         : Damac Hills Baghdad
  • المهندس المصمم      : علي طارق يوسف - مهندس كهرباء
  • تاريخ وتوقيت الإصدار: 2026-12-22 17:29
  • المرجع القياسي العام: IEC 60364-5-52 / IEC 60364-4-43 / IEC 60228

────────────────────────────────────────────────────────────────────────────
  ثانياً: ملخص المعطيات الهندسية (Design Parameters Summary)
────────────────────────────────────────────────────────────────────────────
  • قدرة الحمل (P)              : 55.00 kW
  • جهد النظام والتردد          : 400 V (3-Phase, 50 Hz)
  • معامل القدرة (cosφ)         : 0.85  |  الكفاءة (η): 1.00
  • طول مسار الكابل (L)         : 90.0 m
  • نوع الموصل والعزل           : نحاس (Copper) / XLPE (90°C)
  • طريقة التمديد               : C - كابل مثبت مباشرة على السطح (Clipped Direct)
  • درجة الحرارة المحيطة        : 40.0 °C  |  عدد الدوائر المجمعة: 1
  • معامل التصحيح الإجمالي (Ct×Cg×Cs): 0.910
  • هبوط الجهد المسموح به       : ≤ 3.0%
  • هبوط الجهد الفعلي المحسوب   : 8.88 V (2.22%) — مطابق ✅ (ضمن الحد المسموح)

────────────────────────────────────────────────────────────────────────────
  ثالثاً: نتائج الحساب والتوصية الفنية (Result & Technical Recommendation)
────────────────────────────────────────────────────────────────────────────
  • تيار الحمل الكامل (Ib)      : 93.39 A
  ★ مقطع الكابل الموصى به       : 35 mm² (نحاس / XLPE)
  ★ حجم القاطع المناسب (In)     : 100 A (MCB / MCCB — 3P/4P)
  • السعة الجدولية (It)         : 147.0 A
  • السعة الفعلية المصححة (Iz)  : 133.77 A
  • شرط التنسيق والحماية        : 93.39 ≤ 100 ≤ 133.77 A — مطابق ✅ (Ib ≤ In ≤ Iz)
  • المعيار الحاكم في الاختيار  : هبوط الجهد (Voltage Drop <= 3.0%)
  • الفواقد الحرارية (I²R)      : 1573.6 W (2.86% من قدرة الحمل)

  ► حالة المطابقة الفنية النهائية: مطابق فنياً لمعايير IEC — معتمد للتنفيذ الأولي ✅

────────────────────────────────────────────────────────────────────────────
  رابعاً: بنود معايير IEC المعتمدة في هذا التصميم (Applicable IEC Clauses)
────────────────────────────────────────────────────────────────────────────
  1. IEC 60364-5-52 (Table B.52.5): تحديد السعة المرجعية للتيار (It) لـ 3 موصلات محملة.
  2. IEC 60364-5-52 (Table B.52.14): عامل تصحيح درجة الحرارة (Ct = 0.910).
  3. IEC 60364-5-52 (Table B.52.17): عامل تصحيح تجميع الكابلات (Cg = 1.000).
  4. IEC 60364-5-52 (Clause 525 / Annex G, G.52.1): التحقق من هبوط الجهد (≤ 3.0%).
  5. IEC 60364-4-43 (Clause 433.1): تنسيق الحماية من زيادة الحمل (Ib ≤ In ≤ Iz).
  6. IEC 60228: المقاطع القياسية وأقصى مقاومة تيار مستمر (Class 2) عند 20°C.
  7. IEC 60898 / IEC 60947-2: القيم القياسية لقواطع الدائرة (MCB / MCCB).

────────────────────────────────────────────────────────────────────────────
  ملاحظة: يجب التحقق من تيار القصر (IEC 60364-4-43 / Adiabatic) وبيانات المصنّع قبل التنفيذ النهائي.
  إعداد واعتماد المهندس المصمم: علي طارق يوسف - مهندس كهرباء
╚══════════════════════════════════════════════════════════════════════════╝
```

</details>

---

## Repository Structure

```text
Electrical-Engineer-Brain/
├── cable_calculator.py   # 3-phase IEC cable sizing engine, CLI, & compliance report generator
└── README.md             # Project documentation & technical reference
```

---

## Development Roadmap

The following engineering modules are planned for upcoming releases:

- [x] **Cable Sizing & Technical Compliance Engine** — 3-phase IEC 60364-5-52 sizing, derating, 3% voltage drop verification, breaker coordination, and automated `Cable_Report.txt` export.
- [ ] **Generator Sizing** — Standby & prime-rated diesel generator sizing (ISO 8528) accounting for step loading, motor starting kVA, altitude/ambient derating, and power factor.
- [ ] **Transformer Sizing** — Distribution transformer capacity selection (IEC 60076), diversity/demand factors, ambient derating, load loss evaluation, and future expansion margins.
- [ ] **Short Circuit Calculations** — Symmetrical/asymmetrical three-phase fault currents (`IEC 60909`), adiabatic cable withstand verification ($I^2t = k^2S^2$), and switchgear breaking-capacity checks.
- [ ] **Planned Enhancements** — Parallel cable run sizing for loads exceeding `300 mm²`, automated `pytest` verification suite, and English/Arabic report language toggle.

---

## Engineering Disclaimer

Calculations and compliance reports produced by this toolkit are intended for preliminary electrical design, engineering estimation, and educational purposes. Final construction designs must always be verified against the cable manufacturer's certified datasheet (including AC resistance and skin/proximity effects for large conductors), site-specific installation conditions, short-circuit withstand requirements (`IEC 60364-4-43` / `IEC 60909`), and locally adopted codes by a licensed electrical engineer.

---

<p align="center">
  Designed &amp; Maintained by <strong>Eng. Ali Tariq Yousif — Electrical Engineer</strong>
</p>
## Tools
- cable_calculator.py: cable sizing and voltage drop
- gen_transformer_sizer.py: preliminary transformer and generator sizing
- short_circuit_check.py: preliminary short-circuit and cable thermal check
- solar_sizing.py: preliminary solar PV sizing

## Disclaimer
These tools are intended for learning and preliminary engineering estimations only. All calculations and standard references must be independently verified against project specifications, adopted standards, and manufacturer data before construction or professional use.
