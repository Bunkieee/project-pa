from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


@dataclass
class ExcelChange:
    source_ref: str
    content: str
    metadata: dict[str, Any]


class ExcelTemplateParser:
    required_headers = ["supplier", "item", "confirm_by", "need_by", "status"]

    def parse_template_v1(self, file_path: Path) -> list[ExcelChange]:
        workbook = load_workbook(filename=file_path, data_only=True)
        sheet = workbook.active

        header_row_idx, header_map = self._detect_headers(sheet)
        if header_row_idx is None or header_map is None:
            return []

        changes: list[ExcelChange] = []
        row_idx = header_row_idx + 1
        while True:
            supplier = self._value(sheet.cell(row=row_idx, column=header_map["supplier"]).value)
            item = self._value(sheet.cell(row=row_idx, column=header_map["item"]).value)
            if not supplier and not item:
                break
            confirm_by = self._value(sheet.cell(row=row_idx, column=header_map["confirm_by"]).value)
            need_by = self._value(sheet.cell(row=row_idx, column=header_map["need_by"]).value)
            status = self._value(sheet.cell(row=row_idx, column=header_map["status"]).value)
            row_payload = {
                "supplier": supplier,
                "item": item,
                "confirm_by": confirm_by,
                "need_by": need_by,
                "status": status,
                "sheet": sheet.title,
                "row": row_idx,
            }
            source_ref = f"{file_path.name}:{sheet.title}:{row_idx}"
            content = (
                f"Excel update supplier={supplier} item={item} status={status} "
                f"confirm_by={confirm_by} need_by={need_by}"
            )
            changes.append(ExcelChange(source_ref=source_ref, content=content, metadata=row_payload))
            row_idx += 1

        return changes

    def _detect_headers(self, sheet: Any) -> tuple[int | None, dict[str, int] | None]:
        for row_idx in range(1, 31):
            row_values = {}
            for col_idx in range(1, 40):
                val = sheet.cell(row=row_idx, column=col_idx).value
                if val is None:
                    continue
                key = str(val).strip().lower().replace(" ", "_")
                row_values[key] = col_idx
            if all(header in row_values for header in self.required_headers):
                return row_idx, row_values
        return None, None

    @staticmethod
    def _value(value: Any) -> str:
        if value is None:
            return ""
        return str(value).strip()
