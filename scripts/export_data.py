#!/usr/bin/env python3
"""Export normalized CSV files from the anonymized INDI workbook."""

from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/raw/INDI_anonymized_data_and_analysis.xlsx"
OUTPUT = ROOT / "data/processed"

PROTOTYPE_METRICS = [
    ("total_mass", 2.37, "kg"),
    ("dimensions", "39 x 27 x 69.5", "cm"),
    ("maximum_speed", 0.4, "m/s"),
    ("continuous_operation", 27, "min"),
    ("test_session_duration", "3-7", "min"),
    ("routes_executed", 76, "count"),
]

ROLE_MAP = {
    "Visitante": "visitor",
    "Docente": "faculty",
    "Estudiante": "student",
}
OUTCOME_MAP = {
    "Correcto": "correct",
    "falso positivo": "false_positive",
    "falso negativo": "false_negative",
}
CATEGORY_MAP = {
    "Laboratorios": "laboratories",
    "Carreras": "academic_programs",
}
QUALITY_MAP = {
    "Alta": "high",
    "Respuesta Incorrecta": "incorrect",
    "Nula": "null",
}


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    workbook = load_workbook(INPUT, data_only=True)

    # Prototype specifications retain source notes while providing normalized fields.
    ws = workbook["Datos Robot"]
    prototype = []
    for index, (metric, value, unit) in enumerate(PROTOTYPE_METRICS, start=2):
        prototype.append({
            "metric": metric,
            "value": value,
            "unit": unit,
            "source_value": ws.cell(index, 2).value,
            "notes": ws.cell(index, 3).value or "",
        })
    pd.DataFrame(prototype).to_csv(OUTPUT / "prototype_specifications.csv", index=False)

    ws = workbook["Movimientos_raw"]
    motion = []
    for idx, row in enumerate(ws.iter_rows(min_row=2, max_row=11, values_only=True), start=1):
        motion.append({
            "trial": idx,
            "forward_1m_m": row[0],
            "forward_2m_m": row[1],
            "rotation_90_deg": row[2],
            "rotation_180_deg": row[3],
        })
    pd.DataFrame(motion).to_csv(OUTPUT / "motion_trials.csv", index=False)

    ws = workbook["voz_raw"]
    voice = []
    for condition, start, end in [
        ("quiet", 3, 12),
        ("conversational_noise", 17, 26),
    ]:
        trial = 0
        for row_index in range(start, end + 1):
            if ws.cell(row_index, 1).value is None:
                continue
            trial += 1
            source_outcome = ws.cell(row_index, 3).value
            source_category = ws.cell(row_index, 2).value
            source_quality = ws.cell(row_index, 5).value
            voice.append({
                "condition": condition,
                "trial": trial,
                "query_category": CATEGORY_MAP.get(source_category, source_category),
                "outcome": OUTCOME_MAP.get(source_outcome, source_outcome),
                "observation": ws.cell(row_index, 4).value or "",
                "response_quality": QUALITY_MAP.get(source_quality, source_quality),
                "latency_s": ws.cell(row_index, 7).value,
            })
    pd.DataFrame(voice).to_csv(OUTPUT / "voice_trials.csv", index=False)

    ws = workbook["usuarios_raw"]
    users = []
    for row_index in range(4, ws.max_row + 1):
        if ws.cell(row_index, 1).value is None:
            continue
        source_role = ws.cell(row_index, 2).value
        users.append({
            "participant_id": f"P{len(users)+1:02d}",
            "age": ws.cell(row_index, 1).value,
            "role": ROLE_MAP.get(source_role, source_role),
            "assigned_tasks": ws.cell(row_index, 3).value,
            "completed_tasks": ws.cell(row_index, 4).value,
            "total_time_min": ws.cell(row_index, 5).value,
            "errors": ws.cell(row_index, 6).value,
            "assistance_requests": ws.cell(row_index, 7).value,
            "overall_rating_1_to_5": ws.cell(row_index, 8).value,
        })
    pd.DataFrame(users).to_csv(OUTPUT / "user_trials.csv", index=False)

    motion_summary = pd.read_excel(INPUT, sheet_name="Summary_Motion")
    motion_summary["Command"] = [
        "forward_1m", "forward_2m", "rotation_90_deg", "rotation_180_deg"
    ]
    motion_summary.to_csv(OUTPUT / "motion_summary.csv", index=False)

    for sheet, filename in [
        ("Summary_Voice", "voice_summary.csv"),
        ("Summary_Users", "user_summary.csv"),
    ]:
        pd.read_excel(INPUT, sheet_name=sheet).to_csv(OUTPUT / filename, index=False)

    print(f"Exported normalized data to {OUTPUT}")


if __name__ == "__main__":
    main()
