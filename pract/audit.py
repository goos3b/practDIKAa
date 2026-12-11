"""ПР № 4 (Вариант А): статистика энергоаудита, set-выборки и акт report.txt."""

from pathlib import Path
from typing import Any

from loader import FLOOR_ID, KNOWN_ROOMS, N, load_meters

Record = dict[str, Any]

# Нормативы этажа для N=32
POWER_MAX: float = 6.0 + 0.5 * (N % 8)      # 6.0
WATER_MAX: float = 40.0 + 5.0 * (N % 6)     # 50.0
TEMP_MIN: float = 18.0
TEMP_MAX: float = 25.0 + float(N % 4)       # 25.0

def median(values: list[float]) -> float:
    """Медиана числового ряда без изменения исходного списка."""
    if not values:
        raise ValueError("Нельзя вычислить медиану пустого списка")

    ordered = sorted(values)
    mid = len(ordered) // 2

    if len(ordered) % 2 == 1:
        return ordered[mid]

    return (ordered[mid - 1] + ordered[mid]) / 2

def find_violations(records: list[Record]) -> list[Record]:
    """Проверяет каждую запись по нормативам света, воды и температуры."""
    violations: list[Record] = []

    for rec in records:
        if rec["power_kwh"] > POWER_MAX:
            violations.append(
                {**rec, "type": "СВЕТ_ПЕРЕРАСХОД", "val": rec["power_kwh"]}
            )

        if rec["water_l"] > WATER_MAX:
            violations.append(
                {**rec, "type": "ВОДА_ПРОТЕЧКА", "val": rec["water_l"]}
            )

        if not (TEMP_MIN <= rec["temp_c"] <= TEMP_MAX):
            violations.append(
                {**rec, "type": "ТЕМП_НАРУШЕНИЕ", "val": rec["temp_c"]}
            )

    return violations

def _fmt_rooms(rooms: set[str]) -> str:
    return ", ".join(sorted(rooms)) if rooms else "нет"

def build_report(records: list[Record], err_count: int, violations: list[Record]) -> str:
    """Формирует итоговый акт энергоаудита для коменданта корпуса."""
    by_room: dict[str, list[Record]] = {}

    for rec in records:
        by_room.setdefault(rec["room_id"], []).append(rec)

    lines: list[str] = [
        "=" * 72,
        f"АКТ ЭНЕРГОАУДИТА КОРПУСА № 12 · ЭТАЖ {FLOOR_ID} (Вариант А, N={N})",
        "=" * 72,
        f"1. ЗАГРУЗКА CSV: принято {len(records)} строк | отсеяно в errors.log: {err_count}",
        "",
        "2. СВОДКА ПО АУДИТОРИЯМ (Свет ср/медиана, Сумма воды, Мин..Макс T):",
    ]

    for room in sorted(by_room):
        recs = by_room[room]
        pwr = [r["power_kwh"] for r in recs]
        wtr = [r["water_l"] for r in recs]
        tmp = [r["temp_c"] for r in recs]

        lines.append(
            f"  Ауд. {room}: свет {sum(pwr) / len(pwr):.2f} / мед. {median(pwr):.2f} кВт*ч | "
            f"вода {sum(wtr):.0f} л | T {min(tmp):.1f}..{max(tmp):.1f} °C"
        )

    # Рейтинг проблемных аудиторий
    counts: dict[str, int] = {}
    for v in violations:
        counts[v["room_id"]] = counts.get(v["room_id"], 0) + 1

    ranking = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))

    lines.append(f"\n3. РЕЙТИНГ НАРУШЕНИЙ (всего зафиксировано: {len(violations)} случаев):")

    if ranking:
        for idx, (room, cnt) in enumerate(ranking, start=1):
            types = sorted({v["type"] for v in violations if v["room_id"] == room})
            lines.append(
                f"  {idx}. Ауд. {room} — {cnt} наруш. ({', '.join(types)})"
            )
    else:
        lines.append("  Нарушений не обнаружено.")

    # Выборки на множествах set
    pwr_rooms = {v["room_id"] for v in violations if v["type"] == "СВЕТ_ПЕРЕРАСХОД"}
    water_rooms = {v["room_id"] for v in violations if v["type"] == "ВОДА_ПРОТЕЧКА"}
    tmp_rooms = {v["room_id"] for v in violations if v["type"] == "ТЕМП_НАРУШЕНИЕ"}

    both_pwr_tmp = pwr_rooms & tmp_rooms
    all_bad = pwr_rooms | water_rooms | tmp_rooms
    exemplary = KNOWN_ROOMS - all_bad

    lines.extend(
        [
            "",
            "4. SET-ВЫБОРКИ:",
            f"  Перерасход света: {_fmt_rooms(pwr_rooms)}",
            f"  Протечки воды: {_fmt_rooms(water_rooms)}",
            f"  Нарушения температуры: {_fmt_rooms(tmp_rooms)}",
            f"  Одновременно свет + температура: {_fmt_rooms(both_pwr_tmp)}",
            f"  Образцовые аудитории без нарушений: {_fmt_rooms(exemplary)}",
            "",
            "5. ИТОГ: акт сформирован автоматически, дефектные строки изолированы в errors.log.",
            "=" * 72,
        ]
        )

    return "\n".join(lines)

def main() -> None:
    # TC-01: автопроверки медианы
    assert median([1.0, 3.0, 2.0]) == 2.0
    sample = [4.0, 1.0, 3.0, 2.0]
    sample_copy = sample.copy()
    assert median(sample) == 2.5
    assert sample == sample_copy, "median() не должен менять исходный список"
    assert median([5.0]) == 5.0

    records, errors = load_meters("meters.csv")
    violations = find_violations(records)
    report = build_report(records, len(errors), violations)

    Path("report.txt").write_text(report, encoding="utf-8")

    print(report)
    print(f"\n[OK] report.txt сохранён. Отклонено строк: {len(errors)}")

if __name__ == "__main__":
    main()