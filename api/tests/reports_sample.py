"""A fictitious formula sheet (NFR-04) in the shape of formula-maker's `getFormulaSheet`."""

from __future__ import annotations

import copy
from typing import Any

SHEET: dict[str, Any] = {
    "formulaNumber": "KN-07",
    "formulaName": "Krem nawilżający testowy",
    "versionNumber": 3,
    "productType": "leave-on",
    "batchSize": "1000.0",
    "supersededBy": None,
    "phases": [
        {
            "letter": "A",
            "description": "Faza wodna",
            "lines": [
                {
                    "rawMaterialCode": "S-001",
                    "tradeName": "Woda demineralizowana",
                    "inciNames": ["Aqua"],
                    "share": "79.500",
                    "qs": True,
                    "mass": "795.0",
                },
                {
                    "rawMaterialCode": "S-014",
                    "tradeName": "=Gliceryna 99,5%",
                    "inciNames": ["Glycerin"],
                    "share": "5.000",
                    "qs": False,
                    "mass": "50.0",
                },
            ],
        },
        {
            "letter": "B",
            "description": "",
            "lines": [
                {
                    "rawMaterialCode": "S-102",
                    "tradeName": "Emulgator testowy",
                    "inciNames": ["Cetearyl Alcohol", "Ceteareth-20"],
                    "share": "15.500",
                    "qs": False,
                    "mass": "155.0",
                }
            ],
        },
    ],
    "totalShare": "100.000",
    "totalMass": "1000.0",
    "deviations": [
        {
            "inci": "Glycerin",
            "ingredientTotal": "5.000",
            "decidedBy": {"id": "7d0f3c1e-2b4a-4c5d-8e6f-0a1b2c3d4e5f", "name": "Anna Testowa"},
            "decidedAt": "2026-11-30T10:15:00Z",
        }
    ],
    "approvedBy": {"id": "0f1e2d3c-4b5a-4968-8776-655443322110", "name": "Jan Przykładowy"},
    "approvedAt": "2026-12-01T09:00:00Z",
}


def request(report_format: str = "pdf", **changes: Any) -> dict[str, Any]:
    data = copy.deepcopy(SHEET)
    data.update(changes)
    return {"type": "formula-sheet", "format": report_format, "data": data}
