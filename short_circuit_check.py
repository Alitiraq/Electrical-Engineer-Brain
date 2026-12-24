"""Preliminary short circuit and cable thermal check (learning tool)."""
from datetime import date
from math import sqrt
from pathlib import Path

BREAKERS = [10, 16, 25, 36, 50, 65, 85]  # kA
SIZES = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120,
         150, 185, 240, 300, 400, 500, 630]  # mm2
K = {"1": ("نحاس XLPE", 143), "2": ("ألمنيوم XLPE", 94)}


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


def calculate(kva, volts, z_percent, seconds, k):
    rated = kva * 1000 / (sqrt(3) * volts)
    fault = rated / (z_percent / 100)
    min_area = fault * sqrt(seconds) / k
    breaker = next((b for b in BREAKERS if b >= fault / 1000), None)
    return rated, fault / 1000, min_area, breaker


def save_report(text):
    for get_folder in (lambda: Path.home() / "Documents", Path.home, Path.cwd):
        try:
            folder = get_folder()
            if str(folder) == folder.anchor:   # never save in "/"
                continue
            path = folder / "short_circuit_report.txt"
            path.write_text(text, encoding="utf-8")
            return path
        except (OSError, RuntimeError):
            continue
    return None


def main():
    project = input("اسم المشروع: ").strip() or "بدون اسم"
    kva = ask_number("قدرة المحول kVA: ", 10, 10000)
    volts = ask_number("الجهد الثانوي V [400]: ", 100, 1000, 400)
    z = ask_number("ممانعة المحول Z% [5]: ", 1, 15, 5)
    print("1) نحاس XLPE  2) ألمنيوم XLPE")
    choice = ""
    while choice not in K:
        choice = str(int(ask_number("مادة الكابل: ", 1, 2)))
    material, k = K[choice]
    area = ask_number("مقطع الكابل mm2: ", 1.5, 630)
    seconds = ask_number("زمن فصل الحماية بالثانية [0.1]: ", 0.01, 5, 0.1)

    rated, fault, min_area, breaker = calculate(kva, volts, z, seconds, k)
    suggested = next((s for s in SIZES if s >= min_area), None)

    lines = [
        "=" * 40,
        "تقرير أولي: تيار القصر وتحمل الكابل",
        "=" * 40,
        "المصمم: علي طارق يوسف - مهندس كهرباء",
        f"المشروع: {project}",
        f"التاريخ: {date.today()}",
        "",
        f"المحول: {kva:g} kVA، {volts:g} V، Z={z:g}%",
        f"التيار المقنن: {rated:.0f} A",
        f"تيار القصر التقديري: {fault:.2f} kA",
        "",
        f"الكابل: {area:g} mm2 {material} (k={k})",
        f"زمن الفصل: {seconds:g} s",
        f"أقل مقطع حرارياً: {min_area:.1f} mm2",
        "النتيجة: " + ("يتحمل حسب هذا الفحص" if area >= min_area
                       else "لا يتحمل حسب هذا الفحص"),
    ]
    if area < min_area:
        lines.append(f"المقطع القياسي التالي: {suggested} mm2"
                     if suggested else "يحتاج دراسة خاصة.")
    lines += ["", f"أقل قدرة قطع مقترحة: {breaker} kA" if breaker
              else "تيار القصر أكبر من 85 kA: يحتاج دراسة خاصة."]
    if seconds < 0.1:
        lines.append("تنبيه: للزمن أقل من 0.1 s استخدم قيمة I2t من المصنع.")
    lines += [
        "",
        "حدود الحساب:",
        "  يهمل ممانعة الشبكة والكابلات، ومساهمة المحركات،",
        "  ومعامل الجهد. لا يكفي وحده لاعتماد القاطع.",
        "مرجع للتحقق: IEC 60909 (لم يُتحقق من الامتثال).",
        "تنبيه: أداة تعليمية للتقدير الأولي فقط. تحقق من",
        "مواصفات المشروع وبيانات الشركة المصنعة.",
    ]
    report = "\n".join(lines)
    print(report)
    path = save_report(report)
    print(f"\nحُفظ التقرير في: {path}" if path else "\nتعذر الحفظ، انسخ التقرير من الشاشة.")


if __name__ == "__main__":
    main()
