"""Preliminary solar PV sizing (learning tool)."""
from datetime import date
from math import ceil
from pathlib import Path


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


def calculate(energy, peak, sun, pr, panel_w, volts, dod, eff, days, factor):
    array_kwp = energy / (sun * pr)
    panels = ceil(array_kwp * 1000 / panel_w)
    battery_kwh = energy * days / (dod * eff)
    return {
        "array": array_kwp, "panels": panels,
        "installed": panels * panel_w / 1000,
        "battery_kwh": battery_kwh,
        "battery_ah": battery_kwh * 1000 / volts,
        "inverter": peak * factor,
    }


def save_report(text):
    for get_folder in (lambda: Path.home() / "Documents", Path.home, Path.cwd):
        try:
            folder = get_folder()
            if str(folder) == folder.anchor:   # never save in "/"
                continue
            path = folder / "solar_report.txt"
            path.write_text(text, encoding="utf-8")
            return path
        except (OSError, RuntimeError):
            continue
    return None


def main():
    project = input("اسم المشروع: ").strip() or "بدون اسم"
    energy = ask_number("الاستهلاك اليومي kWh: ", 0.1, 100000)
    peak = ask_number("أقصى حمل متزامن kW: ", 0.1, 10000)
    sun = ask_number("ساعات الشمس الذروة [5.5]: ", 1, 9, 5.5)
    pr = ask_number("نسبة الأداء PR [0.75]: ", 0.4, 0.95, 0.75)
    panel_w = ask_number("قدرة اللوح W [550]: ", 50, 800, 550)
    volts = ask_number("جهد البطارية V [48]: ", 12, 1000, 48)
    dod = ask_number("عمق التفريغ DoD [0.8]: ", 0.2, 1, 0.8)
    eff = ask_number("كفاءة البطارية والعاكس [0.9]: ", 0.5, 1, 0.9)
    days = ask_number("أيام الاستقلالية [1]: ", 0.1, 7, 1)
    factor = ask_number("معامل العاكس [1.25]: ", 1, 3, 1.25)

    r = calculate(energy, peak, sun, pr, panel_w, volts, dod, eff, days, factor)
    report = "\n".join([
        "=" * 40,
        "تقرير أولي: منظومة شمسية",
        "=" * 40,
        "المصمم: علي طارق يوسف - مهندس كهرباء",
        f"المشروع: {project}",
        f"التاريخ: {date.today()}",
        "",
        f"الاستهلاك اليومي: {energy:g} kWh",
        f"أقصى حمل: {peak:g} kW",
        "",
        f"قدرة الألواح المطلوبة: {r['array']:.2f} kWp",
        f"عدد الألواح: {r['panels']} × {panel_w:g} W "
        f"= {r['installed']:.2f} kWp",
        f"سعة البطارية الاسمية: {r['battery_kwh']:.1f} kWh "
        f"({r['battery_ah']:.0f} Ah عند {volts:g} V)",
        f"قدرة العاكس: {r['inverter']:.2f} kW على الأقل",
        "",
        f"الافتراضات: شمس {sun:g} h، PR={pr:g}، DoD={dod:g}،",
        f"  الكفاءة {eff:g}، الاستقلالية {days:g} يوم.",
        "  يفترض أن كل الاستهلاك يمر عبر البطارية.",
        "  لا يشمل تيار الإقلاع، ولا ترتيب السلاسل،",
        "  ولا الكابلات والحمايات.",
        "تنبيه: أداة تعليمية للتقدير الأولي فقط. تحقق من",
        "بيانات الموقع والحمل ومواصفات الشركة المصنعة.",
    ])
    print(report)
    path = save_report(report)
    print(f"\nحُفظ التقرير في: {path}" if path else "\nتعذر الحفظ، انسخ التقرير من الشاشة.")


if __name__ == "__main__":
    main()
