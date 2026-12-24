"""Preliminary transformer and standby generator sizing (learning tool)."""
from datetime import date
from pathlib import Path

TRANSFORMERS = [100, 160, 250, 400, 630, 800, 1000, 1250, 1600, 2000, 2500]
GENERATORS = [100, 150, 200, 250, 300, 400, 500, 650, 800, 1000, 1250, 1500, 2000]
# Estimated starting kVA multipliers (assumptions, check motor data)
START = {"1": ("DOL", 6.0), "2": ("Star-Delta", 2.0),
         "3": ("Soft-Starter", 3.0), "4": ("VFD", 1.2)}
GROWTH = 0.20          # future growth
MAX_LOADING = 0.80     # generator running load limit
X_TRANSIENT = 0.20     # assumed alternator transient reactance (p.u.)
MAX_DIP = 0.15         # assumed allowed voltage dip at motor start


def ask_number(prompt, low, high, default=None):
    while True:
        text = input(prompt).strip().replace("٫", ".")
        if not text and default is not None:
            return default
        try:
            value = float(text)
        except ValueError:
            print("أدخل رقماً صحيحاً.")
            continue
        if low <= value <= high:
            return value
        print(f"القيمة يجب أن تكون بين {low} و {high}.")


def pick(sizes, needed):
    return next((s for s in sizes if s >= needed), None)


def calculate(load_kw, pf, diversity, motor_kw, motor_pf, motor_eff, factor):
    demand_kva = load_kw * diversity / pf
    design_kva = demand_kva * (1 + GROWTH)
    motor_kva = motor_kw / (motor_pf * motor_eff) if motor_kw else 0.0
    start_kva = motor_kva * factor
    by_running = design_kva / MAX_LOADING
    by_start = start_kva * X_TRANSIENT * (1 - MAX_DIP) / MAX_DIP
    return {
        "demand": demand_kva, "design": design_kva,
        "motor": motor_kva, "start": start_kva,
        "by_running": by_running, "by_start": by_start,
        "tx": pick(TRANSFORMERS, design_kva),
        "gen": pick(GENERATORS, max(by_running, by_start)),
    }


def build_report(project, inputs, method, r):
    load_kw, pf, diversity, motor_kw = inputs
    lines = [
        "=" * 40,
        "تقرير أولي: اختيار المحول والمولد",
        "=" * 40,
        "المصمم: علي طارق يوسف - مهندس كهرباء",
        f"المشروع: {project}",
        f"التاريخ: {date.today()}",
        "",
        f"الحمل الكلي: {load_kw:g} kW",
        f"معامل القدرة: {pf:g}",
        f"معامل التباين (مضروب بالحمل): {diversity:g}",
        f"حمل التشغيل الحالي: {r['demand']:.1f} kVA",
        f"مع نمو {GROWTH:.0%}: {r['design']:.1f} kVA",
        "",
        "المحول:",
    ]
    if r["tx"]:
        lines.append(f"  السعة القياسية: {r['tx']} kVA "
                     f"(التحميل {r['design'] / r['tx']:.0%})")
    else:
        lines.append("  الحمل أكبر من القائمة: يحتاج دراسة خاصة.")
    lines += ["", "المولد الاحتياطي (Standby):"]
    if motor_kw:
        lines.append(f"  أكبر محرك: {motor_kw:g} kW ({method})")
        lines.append(f"  قدرة الإقلاع التقديرية: {r['start']:.1f} kVA")
    lines.append(f"  المطلوب حسب التشغيل: {r['by_running']:.1f} kVA")
    lines.append(f"  المطلوب حسب هبوط الجهد: {r['by_start']:.1f} kVA")
    if r["gen"]:
        load = r["design"] / r["gen"]
        lines.append(f"  السعة القياسية: {r['gen']} kVA (التحميل {load:.0%})")
        if load < 0.30:
            lines.append("  تنبيه: التحميل منخفض جداً، راجع طريقة الإقلاع.")
    else:
        lines.append("  المطلوب أكبر من القائمة: يحتاج دراسة خاصة.")
    lines += [
        "",
        "الافتراضات:",
        f"  X'd = {X_TRANSIENT}، أقصى هبوط جهد = {MAX_DIP:.0%}",
        "  أكبر محرك ضمن الحمل الكلي، ولا يشمل الحساب",
        "  تصحيح الحرارة والارتفاع ولا التوافقيات.",
        "",
        "المراجع للتحقق: ISO 8528 (تقنين وأداء المولدات)،",
        "IEC 60076 (المحولات). لم يُتحقق من الامتثال لها.",
        "تنبيه: أداة تعليمية للتقدير الأولي فقط. تحقق من",
        "مواصفات المشروع وبيانات الشركة المصنعة.",
    ]
    return "\n".join(lines)


def save_report(text):
    for get_folder in (lambda: Path.home() / "Documents", Path.home, Path.cwd):
        try:
            folder = get_folder()
            if str(folder) == folder.anchor:   # never save in "/"
                continue
            path = folder / "sizing_report.txt"
            path.write_text(text, encoding="utf-8")
            return path
        except (OSError, RuntimeError):
            continue
    return None


def main():
    project = input("اسم المشروع: ").strip() or "بدون اسم"
    load_kw = ask_number("الحمل الكلي kW: ", 0.1, 100000)
    pf = ask_number("معامل القدرة [0.85]: ", 0.1, 1, 0.85)
    diversity = ask_number("معامل التباين من 0.1 إلى 1 [0.8]: ", 0.1, 1, 0.8)
    while True:
        motor_kw = ask_number("أكبر محرك kW (0 إن لم يوجد): ", 0, load_kw)
        method, factor, m_pf, m_eff = "-", 1.0, 0.85, 0.92
        if motor_kw:
            print("1) DOL  2) Star-Delta  3) Soft-Starter  4) VFD")
            choice = ""
            while choice not in START:
                choice = str(int(ask_number("طريقة الإقلاع: ", 1, 4)))
            method, factor = START[choice]
            m_pf = ask_number("معامل قدرة المحرك [0.85]: ", 0.1, 1, 0.85)
            m_eff = ask_number("كفاءة المحرك [0.92]: ", 0.1, 1, 0.92)
        r = calculate(load_kw, pf, diversity, motor_kw, m_pf, m_eff, factor)
        if r["motor"] <= r["demand"]:
            break
        print("المحرك أكبر من حمل التشغيل. راجع الحمل أو معامل التباين.")
    report = build_report(project, (load_kw, pf, diversity, motor_kw), method, r)
    print(report)
    path = save_report(report)
    print(f"\nحُفظ التقرير في: {path}" if path else "\nتعذر الحفظ، انسخ التقرير من الشاشة.")


if __name__ == "__main__":
    main()
