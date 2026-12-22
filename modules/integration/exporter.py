"""Kaynakları CSV ve JSON dosyasına yazar."""
import csv
import json
from dataclasses import asdict
from pathlib import Path

from core.models import Reference


def reference_to_dict(reference: Reference) -> dict:
    """Kaynağı sözlüğe çevirir. Yerel id başka bilgisayarda anlamsızdır, çıkarılır."""
    data = asdict(reference)
    del data["id"]
    return data


class CSVExporter:
    def export(self, references: list[Reference], path: Path) -> None:
        columns = reference_to_dict(Reference(title="")).keys()

        with open(path, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            for reference in references:
                row = reference_to_dict(reference)
                row["authors"] = json.dumps(row["authors"], ensure_ascii=False)
                writer.writerow(row)


class JSONExporter:
    def export(self, references: list[Reference], path: Path) -> None:
        data = [reference_to_dict(reference) for reference in references]

        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)