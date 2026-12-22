"""
حاسبة مقاطع الكابلات الكهربائية ثلاثية الأطوار (3-Phase) وفق معايير IEC
=====================================================================
المرجع القياسي:
- IEC 60364-5-52: اختيار وتركيب أنظمة التمديدات الكهربائية (سعة التيار، عوامل التصحيح، وهبوط الجهد).
- IEC 60364-4-43: الحماية من زيادة التيار (التنسيق Ib <= In <= Iz).
- IEC 60228: الموصلات الخاصة بالكابلات المعزولة (المقاطع القياسية والمقاومة النوعية DC عند 20°C).
- IEC 60898 / IEC 60947-2: القيم القياسية لقواطع الدائرة (MCB / MCCB).

المؤلف: Electrical-Engineer-Brain
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Literal, Optional, Tuple

# ---------------------------------------------------------------------------
# 1. الثوابت الهندسية والجداول القياسية (IEC Reference Tables)
# ---------------------------------------------------------------------------

DEFAULT_PROJECT_NAME = "مشروع تصميم وتحديد مقاطع الكابلات الكهربائية (3-Phase LV)"
DEFAULT_DESIGN_ENGINEER = "علي طارق يوسف - مهندس كهرباء"
DEFAULT_REPORT_FILENAME = "Cable_Report.txt"

ConductorMaterial = Literal["copper", "aluminium"]
InsulationType = Literal["XLPE", "PVC"]
InstallationMethod = Literal["B1", "C", "D1", "D2"]

# المقاطع القياسية للكابلات وفق IEC 60228 (mm²)
STANDARD_SIZES_MM2: List[float] = [
    1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300
]

# التيارات المقننة القياسية لقواطع الدائرة MCB / MCCB وفق IEC 60898 & IEC 60947-2 (A)
STANDARD_BREAKER_RATINGS_A: List[int] = [
    6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125,
    160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250
]

# أقصى درجة حرارة تشغيل للموصل حسب نوع العزل (°C) — IEC 60364-5-52 Table 52.1
MAX_OPERATING_TEMP_C: Dict[InsulationType, float] = {
    "PVC": 70.0,
    "XLPE": 90.0,
}

# معامل تغير المقاومة مع درجة الحرارة عند 20°C (1/°C)
TEMP_COEFFICIENT_20C: Dict[ConductorMaterial, float] = {
    "copper": 0.00393,
    "aluminium": 0.00403,
}

# أقصى مقاومة تيار مستمر R20 للموصلات المجدولة (Class 2) عند 20°C (Ω/km) — IEC 60228
RESISTANCE_20C_OHM_PER_KM: Dict[ConductorMaterial, Dict[float, float]] = {
    "copper": {
        1.5: 12.1,
        2.5: 7.41,
        4: 4.61,
        6: 3.08,
        10: 1.83,
        16: 1.15,
        25: 0.727,
        35: 0.524,
        50: 0.387,
        70: 0.268,
        95: 0.193,
        120: 0.153,
        150: 0.124,
        185: 0.0991,
        240: 0.0754,
        300: 0.0601,
    },
    "aluminium": {
        # تبدأ الموصلات القياسية للألمنيوم عادةً من 16 mm² وفق IEC 60228
        16: 1.91,
        25: 1.20,
        35: 0.868,
        50: 0.641,
        70: 0.443,
        95: 0.320,
        120: 0.253,
        150: 0.206,
        185: 0.164,
        240: 0.125,
        300: 0.100,
    },
}

# جداول سعة التيار المرجعية (It) بالأمبير (A) لثلاثة موصلات محملة (3-Phase)
# المصدر: IEC 60364-5-52
#   - الجدول B.52.4: عزل PVC (70°C)
#   - الجدول B.52.5: عزل XLPE/EPR (90°C)
# درجة الحرارة المرجعية: 30°C في الهواء (B1, C) و 20°C في التربة (D1, D2)
# مقاومة التربة الحرارية المرجعية: 2.5 K·m/W
#
# طرق التمديد (Installation Methods):
#   B1: كابل في أنبوب (Conduit) أو مجرى على الجدار
#   C : كابل مثبت مباشرة على الجدار أو سطح صلب (Clipped Direct)
#   D1: كابل مدفون داخل أنبوب في الأرض
#   D2: كابل مدفون مباشرة في الأرض
AMPACITY_TABLE_A: Dict[Tuple[InsulationType, ConductorMaterial, InstallationMethod], Dict[float, float]] = {
    # ---------------- PVC 70°C - Copper (Table B.52.4) ----------------
    ("PVC", "copper", "B1"): {
        1.5: 15.5, 2.5: 21, 4: 28, 6: 36, 10: 50, 16: 68, 25: 89, 35: 110,
        50: 134, 70: 171, 95: 207, 120: 239, 150: 262, 185: 296, 240: 346, 300: 394,
    },
    ("PVC", "copper", "C"): {
        1.5: 17.5, 2.5: 24, 4: 32, 6: 41, 10: 57, 16: 76, 25: 96, 35: 119,
        50: 144, 70: 184, 95: 223, 120: 259, 150: 299, 185: 341, 240: 403, 300: 464,
    },
    ("PVC", "copper", "D1"): {
        1.5: 18, 2.5: 24, 4: 30, 6: 38, 10: 50, 16: 64, 25: 82, 35: 98,
        50: 116, 70: 143, 95: 169, 120: 192, 150: 217, 185: 243, 240: 280, 300: 316,
    },
    ("PVC", "copper", "D2"): {
        1.5: 19, 2.5: 24, 4: 33, 6: 41, 10: 54, 16: 70, 25: 92, 35: 110,
        50: 130, 70: 162, 95: 193, 120: 220, 150: 246, 185: 278, 240: 320, 300: 359,
    },
    # ---------------- XLPE 90°C - Copper (Table B.52.5) ----------------
    ("XLPE", "copper", "B1"): {
        1.5: 20, 2.5: 28, 4: 37, 6: 48, 10: 66, 16: 88, 25: 117, 35: 144,
        50: 175, 70: 222, 95: 269, 120: 312, 150: 342, 185: 384, 240: 450, 300: 514,
    },
    ("XLPE", "copper", "C"): {
        1.5: 22, 2.5: 30, 4: 40, 6: 52, 10: 71, 16: 96, 25: 119, 35: 147,
        50: 179, 70: 229, 95: 278, 120: 322, 150: 371, 185: 424, 240: 500, 300: 576,
    },
    ("XLPE", "copper", "D1"): {
        1.5: 21, 2.5: 28, 4: 36, 6: 44, 10: 58, 16: 75, 25: 96, 35: 115,
        50: 135, 70: 167, 95: 197, 120: 223, 150: 251, 185: 281, 240: 324, 300: 365,
    },
    ("XLPE", "copper", "D2"): {
        1.5: 23, 2.5: 30, 4: 39, 6: 49, 10: 65, 16: 84, 25: 107, 35: 129,
        50: 153, 70: 188, 95: 226, 120: 257, 150: 287, 185: 324, 240: 375, 300: 419,
    },
    # ---------------- PVC 70°C - Aluminium (Table B.52.4) ----------------
    ("PVC", "aluminium", "B1"): {
        16: 53, 25: 70, 35: 86, 50: 104, 70: 133, 95: 161, 120: 186,
        150: 204, 185: 230, 240: 269, 300: 306,
    },
    ("PVC", "aluminium", "C"): {
        16: 59, 25: 73, 35: 90, 50: 110, 70: 140, 95: 170, 120: 197,
        150: 227, 185: 259, 240: 305, 300: 351,
    },
    ("PVC", "aluminium", "D1"): {
        16: 50, 25: 64, 35: 77, 50: 91, 70: 112, 95: 132, 120: 150,
        150: 169, 185: 190, 240: 218, 300: 247,
    },
    ("PVC", "aluminium", "D2"): {
        16: 53, 25: 69, 35: 83, 50: 99, 70: 122, 95: 148, 120: 169,
        150: 189, 185: 214, 240: 250, 300: 282,
    },
    # ---------------- XLPE 90°C - Aluminium (Table B.52.5) ----------------
    ("XLPE", "aluminium", "B1"): {
        16: 71, 25: 93, 35: 116, 50: 140, 70: 179, 95: 217, 120: 251,
        150: 267, 185: 300, 240: 351, 300: 402,
    },
    ("XLPE", "aluminium", "C"): {
        16: 76, 25: 90, 35: 112, 50: 136, 70: 174, 95: 211, 120: 245,
        150: 283, 185: 323, 240: 382, 300: 440,
    },
    ("XLPE", "aluminium", "D1"): {
        16: 59, 25: 75, 35: 90, 50: 106, 70: 130, 95: 154, 120: 174,
        150: 197, 185: 220, 240: 253, 300: 286,
    },
    ("XLPE", "aluminium", "D2"): {
        16: 64, 25: 82, 35: 98, 50: 117, 70: 144, 95: 172, 120: 197,
        150: 220, 185: 250, 240: 290, 300: 326,
    },
}

# عامل تصحيح درجة الحرارة المحيطة في الهواء (مرجع 30°C) — Table B.52.14
TEMP_CORRECTION_AIR: Dict[InsulationType, Dict[int, float]] = {
    "PVC": {
        10: 1.22, 15: 1.17, 20: 1.12, 25: 1.06, 30: 1.00,
        35: 0.94, 40: 0.87, 45: 0.79, 50: 0.71, 55: 0.61, 60: 0.50,
    },
    "XLPE": {
        10: 1.15, 15: 1.12, 20: 1.08, 25: 1.04, 30: 1.00,
        35: 0.96, 40: 0.91, 45: 0.87, 50: 0.82, 55: 0.76,
        60: 0.71, 65: 0.65, 70: 0.58, 75: 0.50, 80: 0.41,
    },
}

# عامل تصحيح درجة حرارة التربة للكابلات المدفونة (مرجع 20°C) — Table B.52.15
TEMP_CORRECTION_GROUND: Dict[InsulationType, Dict[int, float]] = {
    "PVC": {
        10: 1.10, 15: 1.05, 20: 1.00, 25: 0.95, 30: 0.89,
        35: 0.84, 40: 0.77, 45: 0.71, 50: 0.63, 55: 0.55, 60: 0.45,
    },
    "XLPE": {
        10: 1.07, 15: 1.04, 20: 1.00, 25: 0.96, 30: 0.93,
        35: 0.89, 40: 0.85, 45: 0.80, 50: 0.76, 55: 0.71,
        60: 0.65, 65: 0.60, 70: 0.53, 75: 0.46, 80: 0.38,
    },
}

# عامل تصحيح التجميع (Grouping Factor) للكابلات في الهواء/الأنابيب — Table B.52.17
GROUPING_FACTOR_AIR: Dict[int, float] = {
    1: 1.00, 2: 0.80, 3: 0.70, 4: 0.65, 5: 0.60,
    6: 0.57, 7: 0.54, 8: 0.52, 9: 0.50, 12: 0.45, 16: 0.41, 20: 0.38,
}

# عامل تصحيح التجميع (Grouping Factor) للكابلات المدفونة المتلامسة — Table B.52.20
GROUPING_FACTOR_GROUND: Dict[int, float] = {
    1: 1.00, 2: 0.75, 3: 0.65, 4: 0.60, 5: 0.55, 6: 0.50,
}

# عامل تصحيح المقاومة الحرارية للتربة (مرجع 2.5 K·m/W) — Table B.52.16
SOIL_RESISTIVITY_FACTOR: Dict[float, float] = {
    0.5: 1.28, 0.7: 1.20, 1.0: 1.18, 1.5: 1.10, 2.0: 1.05, 2.5: 1.00, 3.0: 0.96,
}

# وصف عربي مختصر لطرق التمديد
INSTALLATION_METHOD_LABELS: Dict[InstallationMethod, str] = {
    "B1": "B1 - كابل داخل أنبوب/مجرى على الجدار (هواء)",
    "C": "C - كابل مثبت مباشرة على السطح (Clipped Direct)",
    "D1": "D1 - كابل مدفون داخل أنبوب في الأرض",
    "D2": "D2 - كابل مدفون مباشرة في الأرض",
}


# ---------------------------------------------------------------------------
# 2. بنية بيانات نتيجة الحساب (Result Data Structure)
# ---------------------------------------------------------------------------

@dataclass
class CableSizingResult:
    """يخزن جميع المدخلات والنتائج الوسيطة والنهائية لعملية تصميم الكابل."""

    # المدخلات الرئيسية
    power_kw: float
    voltage_v: float
    power_factor: float
    efficiency: float
    length_m: float
    frequency_hz: float
    material: ConductorMaterial
    insulation: InsulationType
    installation_method: InstallationMethod
    ambient_temp_c: float
    num_circuits: int
    soil_resistivity: float
    max_voltage_drop_pct: float

    # النتائج الوسيطة
    full_load_current_a: float
    breaker_rating_a: int
    temp_factor_ct: float
    grouping_factor_cg: float
    soil_factor_cs: float
    total_derating_factor: float
    required_tabulated_ampacity_a: float

    # المقارنة بين معيارَي الاختيار
    size_by_ampacity_mm2: Optional[float]
    size_by_voltage_drop_mm2: Optional[float]

    # النتيجة النهائية المختارة
    selected_size_mm2: Optional[float]
    governing_criterion: str
    tabulated_ampacity_it_a: float
    derated_ampacity_iz_a: float
    operating_resistance_ohm_per_km: float
    reactance_ohm_per_km: float
    voltage_drop_v: float
    voltage_drop_pct: float
    power_loss_w: float
    power_loss_pct: float
    warnings: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 3. الدوال الهندسية الأساسية (Core Calculation Functions)
# ---------------------------------------------------------------------------

def _interpolate_table(table: Dict[float | int, float], key: float) -> float:
    """استكمال خطي (Linear Interpolation) لقيمة بين نقطتين في جدول مرجعي."""
    sorted_keys = sorted(table.keys())
    if key <= sorted_keys[0]:
        return table[sorted_keys[0]]
    if key >= sorted_keys[-1]:
        return table[sorted_keys[-1]]
    if key in table:
        return table[key]

    for low, high in zip(sorted_keys, sorted_keys[1:]):
        if low <= key <= high:
            ratio = (key - low) / (high - low)
            return table[low] + ratio * (table[high] - table[low])
    return table[sorted_keys[-1]]


def calculate_full_load_current(
    power_kw: float,
    voltage_v: float = 400.0,
    power_factor: float = 0.85,
    efficiency: float = 1.0,
) -> float:
    """
    حساب تيار الحمل الكامل (Full Load Current - Ib) لنظام ثلاثي الأطوار متزن.

    المعادلة:
        Ib = (P × 1000) / (√3 × V_L × cosφ × η)

    المعاملات:
        power_kw     : القدرة الفعالة للحمل بالكيلوواط (kW).
        voltage_v    : الجهد الخطي (Line-to-Line) بالفولت (V)، الافتراضي 400 V.
        power_factor : معامل القدرة (cosφ) بين 0 و 1.
        efficiency   : الكفاءة (η) بين 0 و 1 (تكون < 1 للمحركات، و = 1 للأحمال العامة).

    المخرجات:
        تيار الحمل الكامل بالأمبير (A).
    """
    if power_kw <= 0:
        raise ValueError("يجب أن تكون القدرة (power_kw) أكبر من صفر.")
    if voltage_v <= 0:
        raise ValueError("يجب أن يكون الجهد (voltage_v) أكبر من صفر.")
    if not (0 < power_factor <= 1.0):
        raise ValueError("يجب أن يكون معامل القدرة (power_factor) بين 0 و 1.")
    if not (0 < efficiency <= 1.0):
        raise ValueError("يجب أن تكون الكفاءة (efficiency) بين 0 و 1.")

    return (power_kw * 1000.0) / (math.sqrt(3) * voltage_v * power_factor * efficiency)


def select_protective_device(full_load_current_a: float, design_margin: float = 1.0) -> int:
    """
    اختيار القاطع القياسي (In) وفق IEC 60898 / IEC 60947-2 بحيث يحقق In >= Ib × design_margin.

    ملاحظة تصميمية:
        وفق IEC 60364-4-43 يجب تحقق الشرط: Ib <= In <= Iz
        حيث design_margin = 1.0 افتراضياً (أو 1.25 للأحمال المستمرة / المحركات حسب المواصفة).
    """
    required_in = full_load_current_a * design_margin
    for rating in STANDARD_BREAKER_RATINGS_A:
        if rating >= required_in:
            return rating
    raise ValueError(
        f"التيار المطلوب ({required_in:.2f} A) يتجاوز أكبر قاطع قياسي في الجدول "
        f"({STANDARD_BREAKER_RATINGS_A[-1]} A)."
    )


def get_temperature_correction_factor(
    ambient_temp_c: float,
    insulation: InsulationType,
    installation_method: InstallationMethod,
) -> float:
    """
    استخراج عامل تصحيح درجة الحرارة (Ct) وفق IEC 60364-5-52:
      - Table B.52.14 للهواء (B1, C) عند درجة حرارة مرجعية 30°C.
      - Table B.52.15 للتربة (D1, D2) عند درجة حرارة مرجعية 20°C.
    """
    is_buried = installation_method in ("D1", "D2")
    table = (
        TEMP_CORRECTION_GROUND[insulation]
        if is_buried
        else TEMP_CORRECTION_AIR[insulation]
    )
    max_table_temp = max(table.keys())
    if ambient_temp_c > max_table_temp:
        raise ValueError(
            f"درجة الحرارة ({ambient_temp_c}°C) تتجاوز الحد المسموح في جدول IEC "
            f"لعزل {insulation} ({max_table_temp}°C)."
        )
    return _interpolate_table(table, ambient_temp_c)


def get_grouping_correction_factor(
    num_circuits: int,
    installation_method: InstallationMethod,
) -> float:
    """
    استخراج عامل تصحيح التجميع (Cg) وفق IEC 60364-5-52:
      - Table B.52.17 للكابلات المجمعة في الهواء/الأنابيب.
      - Table B.52.20 للكابلات المدفونة المتلامسة.
    """
    if num_circuits < 1:
        raise ValueError("يجب أن يكون عدد الدوائر المجمعة (num_circuits) 1 على الأقل.")

    is_buried = installation_method in ("D1", "D2")
    table = GROUPING_FACTOR_GROUND if is_buried else GROUPING_FACTOR_AIR

    # لا يُسمح برفع السعة بالتجميع؛ نختار القيمة الأقرب للأعلى تحفظياً عند عدم التطابق التام
    if num_circuits in table:
        return table[num_circuits]
    sorted_counts = sorted(table.keys())
    if num_circuits > sorted_counts[-1]:
        return table[sorted_counts[-1]]
    for count in sorted_counts:
        if count >= num_circuits:
            return table[count]
    return table[sorted_counts[-1]]


def get_soil_resistivity_factor(
    soil_resistivity: float,
    installation_method: InstallationMethod,
) -> float:
    """
    استخراج عامل تصحيح المقاومة الحرارية للتربة (Cs) وفق Table B.52.16.
    يُطبق فقط على الكابلات المدفونة (D1, D2)، ويعود بقيمة 1.0 للكابلات في الهواء.
    """
    if installation_method not in ("D1", "D2"):
        return 1.0
    if soil_resistivity <= 0:
        raise ValueError("المقاومة الحرارية للتربة يجب أن تكون قيمة موجبة.")
    return _interpolate_table(SOIL_RESISTIVITY_FACTOR, soil_resistivity)


def calculate_operating_resistance(
    cross_section_mm2: float,
    material: ConductorMaterial,
    insulation: InsulationType,
    operating_temp_c: Optional[float] = None,
) -> float:
    """
    حساب مقاومة الموصل عند درجة حرارة التشغيل الفعلية (Ω/km).

    المعادلة:
        R_T = R_20 × [1 + α_20 × (T - 20)]

    ملاحظة:
        يتم استخدام أقصى درجة حرارة للموصل (70°C لـ PVC، و 90°C لـ XLPE)
        بشكل افتراضي للحصول على حساب تحفظي (Worst-Case) لهبوط الجهد.
    """
    r20 = RESISTANCE_20C_OHM_PER_KM[material][cross_section_mm2]
    alpha = TEMP_COEFFICIENT_20C[material]
    temp_c = operating_temp_c if operating_temp_c is not None else MAX_OPERATING_TEMP_C[insulation]
    return r20 * (1.0 + alpha * (temp_c - 20.0))


def calculate_voltage_drop(
    current_a: float,
    length_m: float,
    cross_section_mm2: float,
    power_factor: float,
    voltage_v: float = 400.0,
    material: ConductorMaterial = "copper",
    insulation: InsulationType = "XLPE",
    frequency_hz: float = 50.0,
    base_reactance_50hz: float = 0.08,
) -> Tuple[float, float, float, float]:
    """
    حساب هبوط الجهد لنظام ثلاثي الأطوار متزن وفق IEC 60364-5-52 Annex G.

    المعادلة:
        ΔV = √3 × I × (L / 1000) × (R × cosφ + X × sinφ)
        ΔV% = (ΔV / V_L) × 100

    ملاحظة:
        قيمة المفاعلة الحثية النموذجية X = 0.08 Ω/km عند تردد 50 Hz للكابلات
        متعددة القلوب منخفضة الجهد (وتُعدّل خطياً عند تغيير التردد، مثل 60 Hz).

    المخرجات:
        tuple يحتوي على: (delta_v_volt, delta_v_percent, r_ohm_per_km, x_ohm_per_km)
    """
    if length_m < 0:
        raise ValueError("طول الكابل يجب أن لا يكون سالباً.")

    length_km = length_m / 1000.0
    r_op = calculate_operating_resistance(cross_section_mm2, material, insulation)
    x_op = base_reactance_50hz * (frequency_hz / 50.0)

    sin_phi = math.sqrt(max(0.0, 1.0 - power_factor ** 2))
    delta_v = math.sqrt(3) * current_a * length_km * (r_op * power_factor + x_op * sin_phi)
    delta_v_pct = (delta_v / voltage_v) * 100.0

    return delta_v, delta_v_pct, r_op, x_op


def calculate_power_loss(
    current_a: float,
    length_m: float,
    r_ohm_per_km: float,
    load_power_kw: float,
) -> Tuple[float, float]:
    """
    حساب القدرة المفقودة حرارياً في الموصلات الثلاثة (I²R Losses).

    المعادلة:
        P_loss (W) = 3 × I² × R × (L / 1000)
    """
    loss_w = 3.0 * (current_a ** 2) * r_ohm_per_km * (length_m / 1000.0)
    loss_pct = (loss_w / (load_power_kw * 1000.0)) * 100.0
    return loss_w, loss_pct


def select_cable_size(
    power_kw: float,
    length_m: float,
    voltage_v: float = 400.0,
    power_factor: float = 0.85,
    efficiency: float = 1.0,
    material: ConductorMaterial = "copper",
    insulation: InsulationType = "XLPE",
    installation_method: InstallationMethod = "C",
    ambient_temp_c: float = 30.0,
    num_circuits: int = 1,
    soil_resistivity: float = 2.5,
    max_voltage_drop_pct: float = 3.0,
    design_margin: float = 1.0,
    frequency_hz: float = 50.0,
) -> CableSizingResult:
    """
    الدالة الرئيسية لاختيار مساحة مقطع الكابل ثلاثي الأطوار وفق منهجية IEC الكاملة:
      1. حساب تيار الحمل الكامل (Ib).
      2. اختيار القاطع القياسي (In >= Ib × design_margin).
      3. حساب عوامل التصحيح الحرارية (Ct, Cg, Cs) والتيار الجدولي الأدنى المطلوب (It_req).
      4. تحديد أقل مقطع قياسي يحقق شرط السعة الحرارية (Iz >= In).
      5. التحقق من شرط هبوط الجهد (ΔV% <= 3%) وترقية المقطع إذا لزم الأمر.
      6. حساب الفواقد الحرارية (I²R) وإصدار النتيجة النهائية.
    """
    warnings: List[str] = []

    # الخطوة 1: حساب تيار الحمل الكامل (Ib)
    ib = calculate_full_load_current(power_kw, voltage_v, power_factor, efficiency)

    # الخطوة 2: اختيار القاطع القياسي (In) لتحقيق Ib <= In
    in_breaker = select_protective_device(ib, design_margin=design_margin)

    # الخطوة 3: حساب عوامل التصحيح (Derating Factors)
    ct = get_temperature_correction_factor(ambient_temp_c, insulation, installation_method)
    cg = get_grouping_correction_factor(num_circuits, installation_method)
    cs = get_soil_resistivity_factor(soil_resistivity, installation_method)
    c_total = ct * cg * cs

    if c_total <= 0:
        raise ValueError("إجمالي عوامل التصحيح يجب أن يكون أكبر من صفر.")

    # السعة الجدولية الدنيا المطلوبة: It_req = In / C_total  (لضمان In <= Iz = It × C_total)
    it_required = in_breaker / c_total

    # جلب جدول السعة المناسب
    ampacity_table = AMPACITY_TABLE_A[(insulation, material, installation_method)]
    available_sizes = [s for s in STANDARD_SIZES_MM2 if s in ampacity_table]

    # الخطوة 4: اختيار أقل مقطع يحقق شرط سعة التيار (Ampacity Criterion)
    size_by_ampacity: Optional[float] = None
    for size in available_sizes:
        if ampacity_table[size] >= it_required:
            size_by_ampacity = size
            break

    if size_by_ampacity is None:
        warnings.append(
            f"التيار الجدولي المطلوب ({it_required:.2f} A) يتجاوز قدرة أكبر كابل مفرد "
            f"({available_sizes[-1]} mm² = {ampacity_table[available_sizes[-1]]} A). "
            "يُوصى باستخدام كابلات متوازية (Parallel Runs)."
        )

    # الخطوة 5: تحديد أقل مقطع يحقق شرط هبوط الجهد المسموح (Voltage Drop Criterion)
    size_by_vd: Optional[float] = None
    for size in available_sizes:
        _, vd_pct_check, _, _ = calculate_voltage_drop(
            current_a=ib,
            length_m=length_m,
            cross_section_mm2=size,
            power_factor=power_factor,
            voltage_v=voltage_v,
            material=material,
            insulation=insulation,
            frequency_hz=frequency_hz,
        )
        if vd_pct_check <= max_voltage_drop_pct:
            size_by_vd = size
            break

    if size_by_vd is None:
        warnings.append(
            f"لا يوجد كابل مفرد حتى {available_sizes[-1]} mm² يحقق هبوط جهد أقل من "
            f"{max_voltage_drop_pct:.1f}%. يُوصى باستخدام كابلات متوازية أو تقليل المسافة."
        )

    # الخطوة 6: اختيار المقطع الأكبر (الأكثر تحفظاً) بين الشرطين
    if size_by_ampacity is not None and size_by_vd is not None:
        if size_by_vd > size_by_ampacity:
            selected_size = size_by_vd
            governing = f"هبوط الجهد (Voltage Drop <= {max_voltage_drop_pct}%)"
        elif size_by_ampacity > size_by_vd:
            selected_size = size_by_ampacity
            governing = "سعة التيار الحرارية (Ampacity / IEC 60364-5-52)"
        else:
            selected_size = size_by_ampacity
            governing = "سعة التيار وهبوط الجهد معاً (متطابقان)"
    else:
        selected_size = None
        governing = "غير متوفر كابل مفرد (يتطلب كابلات متوازية)"

    # حساب الخصائص النهائية للكابل المختار (أو أكبر كابل متاح لعرض القيم التحذيرية)
    eval_size = selected_size if selected_size is not None else available_sizes[-1]
    it_selected = ampacity_table[eval_size]
    iz_selected = it_selected * c_total

    vd_v, vd_pct, r_op, x_op = calculate_voltage_drop(
        current_a=ib,
        length_m=length_m,
        cross_section_mm2=eval_size,
        power_factor=power_factor,
        voltage_v=voltage_v,
        material=material,
        insulation=insulation,
        frequency_hz=frequency_hz,
    )
    loss_w, loss_pct = calculate_power_loss(ib, length_m, r_op, power_kw)

    # تنبيه إضافي عند استخدام مقاطع كبيرة (تأثير القشرة skin effect)
    if eval_size >= 150:
        warnings.append(
            "للمقاطع >= 150 mm² يُنصح بمراجعة كتالوج المصنّع للتحقق من المقاومة المترددة (AC) "
            "وتيار القصر (Short-Circuit Withstand)."
        )

    return CableSizingResult(
        power_kw=power_kw,
        voltage_v=voltage_v,
        power_factor=power_factor,
        efficiency=efficiency,
        length_m=length_m,
        frequency_hz=frequency_hz,
        material=material,
        insulation=insulation,
        installation_method=installation_method,
        ambient_temp_c=ambient_temp_c,
        num_circuits=num_circuits,
        soil_resistivity=soil_resistivity,
        max_voltage_drop_pct=max_voltage_drop_pct,
        full_load_current_a=ib,
        breaker_rating_a=in_breaker,
        temp_factor_ct=ct,
        grouping_factor_cg=cg,
        soil_factor_cs=cs,
        total_derating_factor=c_total,
        required_tabulated_ampacity_a=it_required,
        size_by_ampacity_mm2=size_by_ampacity,
        size_by_voltage_drop_mm2=size_by_vd,
        selected_size_mm2=selected_size,
        governing_criterion=governing,
        tabulated_ampacity_it_a=it_selected,
        derated_ampacity_iz_a=iz_selected,
        operating_resistance_ohm_per_km=r_op,
        reactance_ohm_per_km=x_op,
        voltage_drop_v=vd_v,
        voltage_drop_pct=vd_pct,
        power_loss_w=loss_w,
        power_loss_pct=loss_pct,
        warnings=warnings,
    )


# ---------------------------------------------------------------------------
# 4. دالة طباعة التقرير الهندسي المفصل (Formatted Engineering Report)
# ---------------------------------------------------------------------------

def print_engineering_report(title: str, result: CableSizingResult) -> None:
    """طباعة تقرير تصميم هندسي منظم وواضح لكل خطوة حسابية."""
    mat_ar = "نحاس (Copper)" if result.material == "copper" else "ألمنيوم (Aluminium)"
    method_label = INSTALLATION_METHOD_LABELS[result.installation_method]
    temp_type = "التربة" if result.installation_method in ("D1", "D2") else "الهواء المحيط"
    temp_max = MAX_OPERATING_TEMP_C[result.insulation]

    line = "=" * 72
    print(f"\n{line}")
    print(f"  تقرير حساب مقطع الكابل: {title}")
    print(line)

    print("\n[1] معطيات التصميم (Design Inputs):")
    print(f"    • القدرة الفعالة (P)       : {result.power_kw:.2f} kW")
    print(f"    • جهد النظام (V_L)         : {result.voltage_v:.0f} V (3-Phase, {result.frequency_hz:.0f} Hz)")
    print(f"    • معامل القدرة (cosφ)      : {result.power_factor:.2f}")
    print(f"    • الكفاءة (η)              : {result.efficiency:.2f}")
    print(f"    • طول مسار الكابل (L)      : {result.length_m:.1f} m")
    print(f"    • المادة والعزل            : {mat_ar} / {result.insulation} ({temp_max:.0f}°C)")
    print(f"    • طريقة التمديد            : {method_label}")
    print(f"    • درجة حرارة {temp_type:<14}: {result.ambient_temp_c:.1f} °C")
    print(f"    • عدد الدوائر المجمعة      : {result.num_circuits}")
    if result.installation_method in ("D1", "D2"):
        print(f"    • مقاومة التربة الحرارية   : {result.soil_resistivity:.2f} K·m/W")
    print(f"    • أقصى هبوط جهد مسموح      : {result.max_voltage_drop_pct:.1f}%")

    print("\n[2] خطوات الحساب الهندسي (Step-by-Step IEC Calculations):")
    print(f"    • الخطوة 1 - تيار الحمل الكامل (Ib)     : {result.full_load_current_a:.2f} A")
    print(f"    • الخطوة 2 - القاطع القياسي المقترح (In): {result.breaker_rating_a} A")
    print(f"    • الخطوة 3 - عوامل التصحيح الحرارية     :")
    print(f"        - عامل الحرارة (Ct)                 : {result.temp_factor_ct:.3f}")
    print(f"        - عامل التجميع (Cg)                 : {result.grouping_factor_cg:.3f}")
    print(f"        - عامل التربة (Cs)                  : {result.soil_factor_cs:.3f}")
    print(f"        - المعامل الإجمالي (C_total)        : {result.total_derating_factor:.3f}")
    print(f"        - السعة الجدولية المطلوبة (It_req)  : {result.required_tabulated_ampacity_a:.2f} A")

    amp_str = f"{result.size_by_ampacity_mm2:g} mm²" if result.size_by_ampacity_mm2 else "غير متوفر (مفرد)"
    vd_str = f"{result.size_by_voltage_drop_mm2:g} mm²" if result.size_by_voltage_drop_mm2 else "غير متوفر (مفرد)"
    print(f"    • الخطوة 4 - المقطع حسب سعة التيار      : {amp_str}")
    print(f"    • الخطوة 5 - المقطع حسب هبوط الجهد      : {vd_str}")

    print("\n[3] النتيجة النهائية (Final Selection):")
    if result.selected_size_mm2 is not None:
        status_vd = "مطابق ✅" if result.voltage_drop_pct <= result.max_voltage_drop_pct else "غير مطابق ❌"
        coord_ok = result.full_load_current_a <= result.breaker_rating_a <= result.derated_ampacity_iz_a
        status_coord = "مطابق ✅" if coord_ok else "غير مطابق ❌"

        print(f"    ★ مساحة المقطع المختارة    : {result.selected_size_mm2:g} mm² (3-Core/4-Core)")
        print(f"    ★ حجم القاطع المناسب (In)  : {result.breaker_rating_a} A (MCB / MCCB)")
        print(f"    • المعيار الحاكم           : {result.governing_criterion}")
        print(f"    • السعة الجدولية (It)      : {result.tabulated_ampacity_it_a:.1f} A")
        print(f"    • السعة الفعلية المصححة (Iz): {result.derated_ampacity_iz_a:.2f} A")
        print(f"    • التحقق Ib <= In <= Iz    : {result.full_load_current_a:.2f} <= {result.breaker_rating_a} <= {result.derated_ampacity_iz_a:.2f} A  [{status_coord}]")
        print(f"    • المقاومة عند {temp_max:.0f}°C (R)    : {result.operating_resistance_ohm_per_km:.4f} Ω/km  |  X = {result.reactance_ohm_per_km:.3f} Ω/km")
        print(f"    • هبوط الجهد الفعلي (ΔV)   : {result.voltage_drop_v:.2f} V ({result.voltage_drop_pct:.2f}%)  [{status_vd}]")
        print(f"    • الفواقد الحرارية (I²R)   : {result.power_loss_w:.1f} W ({result.power_loss_pct:.2f}% من الحمل)")
    else:
        print("    ✖ لم يُعثر على كابل مفرد قياسي يحقق جميع الشروط.")
        print(f"    ★ حجم القاطع المناسب (In)  : {result.breaker_rating_a} A (MCB / MCCB)")
        print(f"    • أعلى كابل مفرد تم فحصه يعطي: ΔV = {result.voltage_drop_pct:.2f}%, Iz = {result.derated_ampacity_iz_a:.2f} A")

    if result.warnings:
        print("\n[!] ملاحظات وتنبيهات هندسية:")
        for warning in result.warnings:
            print(f"    ⚠ {warning}")

    print(line)


def build_technical_compliance_report(
    result: CableSizingResult,
    project_name: str = DEFAULT_PROJECT_NAME,
    engineer_name: str = DEFAULT_DESIGN_ENGINEER,
) -> str:
    """
    إنشاء نص 'تقرير المطابقة الفني' (Technical Compliance Report) بصيغة استشارية
    احترافية تتضمن بيانات المشروع والمهندس، ملخص المعطيات، التوصية الفنية،
    وبنود معايير IEC المعتمدة في التصميم.
    """
    mat_ar = "نحاس (Copper)" if result.material == "copper" else "ألمنيوم (Aluminium)"
    method_label = INSTALLATION_METHOD_LABELS[result.installation_method]
    temp_max = MAX_OPERATING_TEMP_C[result.insulation]
    is_buried = result.installation_method in ("D1", "D2")

    # تحديد بنود جداول IEC الفعلية المستخدمة في هذه الحالة
    ampacity_table_ref = "Table B.52.4" if result.insulation == "PVC" else "Table B.52.5"
    temp_table_ref = "Table B.52.15" if is_buried else "Table B.52.14"
    group_table_ref = "Table B.52.20" if is_buried else "Table B.52.17"

    # التحقق من شروط المطابقة
    vd_ok = result.voltage_drop_pct <= result.max_voltage_drop_pct
    coord_ok = (
        result.selected_size_mm2 is not None
        and result.full_load_current_a <= result.breaker_rating_a <= result.derated_ampacity_iz_a
    )
    overall_ok = result.selected_size_mm2 is not None and vd_ok and coord_ok

    vd_status = "مطابق ✅ (ضمن الحد المسموح)" if vd_ok else "غير مطابق ❌ (تجاوز الحد المسموح)"
    coord_status = "مطابق ✅ (Ib ≤ In ≤ Iz)" if coord_ok else "غير مطابق ❌"
    overall_status = (
        "مطابق فنياً لمعايير IEC — معتمد للتنفيذ الأولي ✅"
        if overall_ok
        else "غير مطابق بكابل مفرد — يلزم استخدام كابلات متوازية أو مراجعة التصميم ⚠️"
    )

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    double_line = "╔" + "═" * 74 + "╗"
    mid_line = "╠" + "═" * 74 + "╣"
    bot_line = "╚" + "═" * 74 + "╝"
    sep_line = "─" * 76

    lines: List[str] = [
        double_line,
        f"║{'تقرير مطابقة فني — Technical Compliance Report':^74}║",
        f"║{'نظام توزيع ثلاثي الأطوار (3-Phase LV) وفق معايير IEC':^74}║",
        mid_line,
        "║ أولاً: بيانات المشروع والجهة المصممة                                     ║",
        bot_line,
        f"  • اسم المشروع         : {project_name}",
        f"  • المهندس المصمم      : {engineer_name}",
        f"  • تاريخ وتوقيت الإصدار: {timestamp}",
        f"  • المرجع القياسي العام: IEC 60364-5-52 / IEC 60364-4-43 / IEC 60228",
        "",
        sep_line,
        "  ثانياً: ملخص المعطيات الهندسية (Design Parameters Summary)",
        sep_line,
        f"  • قدرة الحمل (P)              : {result.power_kw:.2f} kW",
        f"  • جهد النظام والتردد          : {result.voltage_v:.0f} V (3-Phase, {result.frequency_hz:.0f} Hz)",
        f"  • معامل القدرة (cosφ)         : {result.power_factor:.2f}  |  الكفاءة (η): {result.efficiency:.2f}",
        f"  • طول مسار الكابل (L)         : {result.length_m:.1f} m",
        f"  • نوع الموصل والعزل           : {mat_ar} / {result.insulation} ({temp_max:.0f}°C)",
        f"  • طريقة التمديد               : {method_label}",
        f"  • درجة الحرارة المحيطة        : {result.ambient_temp_c:.1f} °C  |  عدد الدوائر المجمعة: {result.num_circuits}",
        f"  • معامل التصحيح الإجمالي (Ct×Cg×Cs): {result.total_derating_factor:.3f}",
        f"  • هبوط الجهد المسموح به       : ≤ {result.max_voltage_drop_pct:.1f}%",
        f"  • هبوط الجهد الفعلي المحسوب   : {result.voltage_drop_v:.2f} V ({result.voltage_drop_pct:.2f}%) — {vd_status}",
        "",
        sep_line,
        "  ثالثاً: نتائج الحساب والتوصية الفنية (Result & Technical Recommendation)",
        sep_line,
        f"  • تيار الحمل الكامل (Ib)      : {result.full_load_current_a:.2f} A",
    ]

    if result.selected_size_mm2 is not None:
        lines.extend([
            f"  ★ مقطع الكابل الموصى به       : {result.selected_size_mm2:g} mm² ({'نحاس' if result.material == 'copper' else 'ألمنيوم'} / {result.insulation})",
            f"  ★ حجم القاطع المناسب (In)     : {result.breaker_rating_a} A (MCB / MCCB — 3P/4P)",
            f"  • السعة الجدولية (It)         : {result.tabulated_ampacity_it_a:.1f} A",
            f"  • السعة الفعلية المصححة (Iz)  : {result.derated_ampacity_iz_a:.2f} A",
            f"  • شرط التنسيق والحماية        : {result.full_load_current_a:.2f} ≤ {result.breaker_rating_a} ≤ {result.derated_ampacity_iz_a:.2f} A — {coord_status}",
            f"  • المعيار الحاكم في الاختيار  : {result.governing_criterion}",
            f"  • الفواقد الحرارية (I²R)      : {result.power_loss_w:.1f} W ({result.power_loss_pct:.2f}% من قدرة الحمل)",
        ])
    else:
        lines.extend([
            f"  ✖ مقطع الكابل المفرد          : غير كافٍ حتى 300 mm² (يُوصى بكابلات متوازية)",
            f"  ★ حجم القاطع المناسب (In)     : {result.breaker_rating_a} A (MCB / MCCB — 3P/4P)",
            f"  • أعلى مقطع مفرد تم فحصه      : ΔV = {result.voltage_drop_pct:.2f}%, Iz = {result.derated_ampacity_iz_a:.2f} A",
        ])

    lines.extend([
        "",
        f"  ► حالة المطابقة الفنية النهائية: {overall_status}",
        "",
        sep_line,
        "  رابعاً: بنود معايير IEC المعتمدة في هذا التصميم (Applicable IEC Clauses)",
        sep_line,
        f"  1. IEC 60364-5-52 ({ampacity_table_ref}): تحديد السعة المرجعية للتيار (It) لـ 3 موصلات محملة.",
        f"  2. IEC 60364-5-52 ({temp_table_ref}): عامل تصحيح درجة الحرارة (Ct = {result.temp_factor_ct:.3f}).",
        f"  3. IEC 60364-5-52 ({group_table_ref}): عامل تصحيح تجميع الكابلات (Cg = {result.grouping_factor_cg:.3f}).",
    ])
    if is_buried:
        lines.append(
            f"  4. IEC 60364-5-52 (Table B.52.16): عامل المقاومة الحرارية للتربة (Cs = {result.soil_factor_cs:.3f})."
        )
        next_idx = 5
    else:
        next_idx = 4

    lines.extend([
        f"  {next_idx}. IEC 60364-5-52 (Clause 525 / Annex G, G.52.1): التحقق من هبوط الجهد (≤ {result.max_voltage_drop_pct:.1f}%).",
        f"  {next_idx + 1}. IEC 60364-4-43 (Clause 433.1): تنسيق الحماية من زيادة الحمل (Ib ≤ In ≤ Iz).",
        f"  {next_idx + 2}. IEC 60228: المقاطع القياسية وأقصى مقاومة تيار مستمر (Class 2) عند 20°C.",
        f"  {next_idx + 3}. IEC 60898 / IEC 60947-2: القيم القياسية لقواطع الدائرة (MCB / MCCB).",
    ])

    if result.warnings:
        lines.extend([
            "",
            sep_line,
            "  ملاحظات وتنبيهات هندسية إضافية:",
            sep_line,
        ])
        for warning in result.warnings:
            lines.append(f"  ⚠ {warning}")

    lines.extend([
        "",
        sep_line,
        "  ملاحظة: يجب التحقق من تيار القصر (IEC 60364-4-43 / Adiabatic) وبيانات المصنّع قبل التنفيذ النهائي.",
        f"  إعداد واعتماد المهندس المصمم: {engineer_name}",
        bot_line,
        "",
    ])

    return "\n".join(lines)


def save_compliance_report(
    report_text: str,
    filename: str = DEFAULT_REPORT_FILENAME,
    directory: Optional[Path] = None,
) -> Optional[Path]:
    """
    حفظ تقرير المطابقة الفني في ملف نصي بترميز UTF-8 داخل المسار الحالي (Path.cwd())
    دون الاعتماد على __file__، مع معالجة أخطاء الكتابة للبيئات المقيدة (مثل الهواتف).
    """
    try:
        target_dir = Path(directory) if directory is not None else Path.cwd()
        report_path = target_dir / filename
        report_path.write_text(report_text, encoding="utf-8")
        return report_path
    except Exception as exc:
        print(f"\n⚠ ملاحظة: تعذّر حفظ ملف التقرير ({filename}) على القرص: {exc}")
        print("  (تم عرض التقرير كاملاً على الشاشة أعلاه بنجاح، يمكنك نسخه مباشرة.)")
        return None


# ---------------------------------------------------------------------------
# 5. الواجهة التفاعلية عبر الكونسول (Interactive CLI)
# ---------------------------------------------------------------------------

def _prompt_positive_float(prompt_text: str) -> float:
    """قراءة رقم عشري موجب من المستخدم مع التحقق من صحة الإدخال."""
    while True:
        raw_value = input(prompt_text).strip().replace(",", ".")
        try:
            value = float(raw_value)
        except ValueError:
            print("    ⚠ خطأ: يرجى إدخال رقم صحيح أو عشري صالح (مثال: 45 أو 120.5).")
            continue
        if value <= 0:
            print("    ⚠ خطأ: يجب أن تكون القيمة أكبر من صفر.")
            continue
        return value


def _prompt_conductor_material() -> ConductorMaterial:
    """قراءة نوع الموصل (نحاس أو ألمنيوم) مع دعم الإدخال بالعربية والإنجليزية والأرقام."""
    copper_aliases = {"1", "copper", "cu", "نحاس"}
    aluminium_aliases = {
        "2", "aluminium", "aluminum", "al",
        "ألمنيوم", "المونيوم", "الومنيوم", "المنيوم", "ألومنيوم",
    }

    print("اختر نوع الموصل:")
    print("  [1] نحاس (Copper)")
    print("  [2] ألمنيوم (Aluminium)")

    while True:
        raw_choice = input("نوع الموصل (1/نحاس أو 2/ألمنيوم): ").strip().lower()
        if raw_choice in copper_aliases:
            return "copper"
        if raw_choice in aluminium_aliases:
            return "aluminium"
        print("    ⚠ خطأ: يرجى اختيار 1 (نحاس / copper) أو 2 (ألمنيوم / aluminium).")


def _prompt_optional_text(prompt_text: str, default: str) -> str:
    """قراءة نص اختياري مع العودة للقيمة الافتراضية عند الضغط على Enter أو EOF."""
    try:
        raw_value = input(prompt_text).strip()
    except EOFError:
        return default
    return raw_value if raw_value else default


def run_interactive() -> None:
    """تشغيل الحاسبة بشكل تفاعلي عبر الكونسول وطباعة وحفظ تقرير المطابقة الفني."""
    line = "=" * 72
    print(f"\n{line}")
    print("  حاسبة مقاطع الكابلات ثلاثية الأطوار (3-Phase) وفق معايير IEC")
    print(f"  المهندس المصمم: {DEFAULT_DESIGN_ENGINEER}")
    print(line)
    print("القيم التصميمية الافتراضية المعتمدة:")
    print("  • الجهد: 400 V (3-Phase, 50 Hz) | معامل القدرة: 0.85 | الكفاءة: 1.00")
    print("  • العزل: XLPE (90°C) | التمديد: Method C | حرارة الجو: 40°C | ΔV <= 3%")
    print(f"{line}\n")

    try:
        power_kw = _prompt_positive_float("أدخل قدرة الحمل بالكيلوواط (kW): ")
        length_m = _prompt_positive_float("أدخل طول مسار الكابل بالمتر (m): ")
        material = _prompt_conductor_material()
        project_name = _prompt_optional_text(
            "أدخل اسم المشروع (اضغط Enter للاسم الافتراضي): ",
            default=DEFAULT_PROJECT_NAME,
        )

        result = select_cable_size(
            power_kw=power_kw,
            length_m=length_m,
            voltage_v=400.0,
            power_factor=0.85,
            efficiency=1.0,
            material=material,
            insulation="XLPE",
            installation_method="C",
            ambient_temp_c=40.0,
            num_circuits=1,
            max_voltage_drop_pct=3.0,
            design_margin=1.0,
        )
        mat_label = "نحاس" if material == "copper" else "ألمنيوم"
        report_title = f"حمل {power_kw:g} kW ({mat_label} XLPE، مسافة {length_m:g} م)"
        print_engineering_report(report_title, result)

        compliance_report = build_technical_compliance_report(
            result=result,
            project_name=project_name,
            engineer_name=DEFAULT_DESIGN_ENGINEER,
        )
        print(f"\n{compliance_report}")

        saved_path = save_compliance_report(compliance_report)
        if saved_path is not None:
            print(f"✅ تم حفظ تقرير المطابقة الفني تلقائياً في الملف:\n   {saved_path}")

    except ValueError as exc:
        print(f"\n    ✖ تعذّر إكمال الحساب: {exc}")
    except (KeyboardInterrupt, EOFError):
        print("\n\nتم إلغاء العملية.")


# ---------------------------------------------------------------------------
# 6. مدخلات تجريبية (Worked Examples)
# ---------------------------------------------------------------------------

def run_examples() -> None:
    """تشغيل أمثلة تطبيقية توضح تأثير الحرارة والمسافة ونوع الموصل."""

    # مثال 1: محرك مضخة 3-Phase بقدرة 45 kW في أجواء صيفية حارة (45°C - العراق مثلاً)
    # المسافة طويلة (180 m) لتوضيح كيف يتحكم شرط هبوط الجهد (3%) ويرفع المقطع فوق حد سعة التيار
    example_1 = select_cable_size(
        power_kw=45.0,
        length_m=180.0,
        voltage_v=400.0,
        power_factor=0.85,
        efficiency=0.92,
        material="copper",
        insulation="XLPE",
        installation_method="C",
        ambient_temp_c=45.0,
        num_circuits=2,
        max_voltage_drop_pct=3.0,
        design_margin=1.0,
    )
    print_engineering_report("مثال 1: محرك مضخة مياه 45 kW (نحاس XLPE، مسافة 180 م)", example_1)

    # مثال 2: مغذي لوحة فرعية 30 kW لمسافة قصيرة (25 m) - هنا غالباً تتحكم سعة التيار
    example_2 = select_cable_size(
        power_kw=30.0,
        length_m=25.0,
        voltage_v=400.0,
        power_factor=0.88,
        efficiency=1.0,
        material="copper",
        insulation="PVC",
        installation_method="B1",
        ambient_temp_c=40.0,
        num_circuits=1,
        max_voltage_drop_pct=3.0,
    )
    print_engineering_report("مثال 2: مغذي لوحة فرعية 30 kW (نحاس PVC في أنبوب، مسافة 25 م)", example_2)

    # مثال 3: كابل تغذية رئيسي مدفون بالأرض 100 kW (ألمنيوم XLPE، مسافة 120 م)
    example_3 = select_cable_size(
        power_kw=100.0,
        length_m=120.0,
        voltage_v=400.0,
        power_factor=0.85,
        efficiency=1.0,
        material="aluminium",
        insulation="XLPE",
        installation_method="D2",
        ambient_temp_c=35.0,
        num_circuits=2,
        soil_resistivity=2.5,
        max_voltage_drop_pct=3.0,
    )
    print_engineering_report("مثال 3: كابل رئيسي مدفون 100 kW (ألمنيوم XLPE، مسافة 120 م)", example_3)


def main() -> None:
    """نقطة التشغيل الرئيسية: الوضع التفاعلي افتراضياً، أو الأمثلة عبر الخيار --examples."""
    if "--examples" in sys.argv[1:]:
        run_examples()
    else:
        run_interactive()


if __name__ == "__main__":
    main()
