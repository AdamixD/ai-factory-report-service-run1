"""The report schemas of `contracts/openapi.yaml`, named like the canon's schemas (ADR-0050).

Named type aliases (`type X = ...`) and classes become the canon's components; fixed-precision
decimals are strings with the canon's pattern (GR-API-001, ADR-0051). Only the shape is
validated: formula-maker owns the sums and totals (spec, clarifications).
"""

from __future__ import annotations

import datetime
import re
import uuid
from collections.abc import Callable
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Any, Literal, TypedDict

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    GetJsonSchemaHandler,
    Strict,
    StringConstraints,
    ValidationError,
    ValidatorFunctionWrapHandler,
    WrapValidator,
)
from pydantic.alias_generators import to_camel
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema, PydanticCustomError

from app.core.decimals import DecimalString

TYPE_NOT_SUPPORTED = "report-type-not-supported"
FORMAT_NOT_SUPPORTED = "report-format-not-supported"


def _refuse_as(code: str, message: str) -> Callable[[object, ValidatorFunctionWrapHandler], object]:
    """Replace the validation error of a value with the invariant's stable `code` (BR-04)."""

    def validate(value: object, handler: ValidatorFunctionWrapHandler) -> object:
        try:
            return handler(value)
        except ValidationError as exc:
            raise PydanticCustomError(code, message) from exc

    return validate


def _string_matching(pattern: str, error_type: str) -> Callable[[object], object]:
    """Accept only a JSON string in the canon's format: Pydantic's lax mode would also take a
    number for a date-time or an unhyphenated UUID, which the canon refuses (gate 3)."""
    compiled = re.compile(pattern)

    def validate(value: object) -> object:
        if isinstance(value, str) and compiled.fullmatch(value):
            return value
        raise PydanticCustomError(error_type, "must be a string matching {pattern}", {"pattern": pattern})

    return validate


# JSON values as the canon types them: RFC 3339 date-times, hyphenated UUIDs, integers that are
# JSON numbers and strict booleans (no "1" or "true").
Moment = Annotated[
    datetime.datetime,
    BeforeValidator(
        _string_matching(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?([Zz]|[+-][0-9]{2}:[0-9]{2})",
            "datetime_type",
        )
    ),
]
Uuid = Annotated[
    uuid.UUID,
    BeforeValidator(_string_matching(r"[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}", "uuid_type")),
]


def _json_number(value: object) -> object:
    """A JSON number: `1` and `1.0` are integers in JSON Schema, `"1"` and `true` are not."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise PydanticCustomError("int_type", "must be a JSON integer")
    return value


Version = Annotated[int, Field(ge=1), BeforeValidator(_json_number)]
Flag = Annotated[bool, Strict()]


class CamelModel(BaseModel):
    """JSON names in camelCase as the canon writes them; Python names in snake_case."""

    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True, validate_by_alias=True)


class ReportType(StrEnum):
    """The report types of contract v1; `bom` is planned (FR-13)."""

    FORMULA_SHEET = "formula-sheet"


class ReportFormat(StrEnum):
    """The report formats of contract v1; `xlsx` is planned (FR-11)."""

    PDF = "pdf"
    CSV = "csv"


type TemplateVersion = Annotated[str, StringConstraints(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")]
type Share = Annotated[Decimal, DecimalString(r"^(100(\.0{1,3})?|[0-9]{1,2}(\.[0-9]{1,3})?)$")]
type Mass = Annotated[Decimal, DecimalString(r"^[0-9]{1,7}(\.[0-9])?$")]
type BatchSize = Annotated[Decimal, DecimalString(r"^(1000000(\.0)?|[1-9][0-9]{0,5}(\.[0-9])?)$")]
type FormulaNumber = Annotated[str, StringConstraints(pattern=r"^[A-ZĄĆĘŁŃÓŚŹŻ]{1,4}-[0-9]{1,4}$")]
type PhaseLetter = Literal["A", "B", "C", "D", "E"]
type ProductType = Literal["leave-on", "rinse-off"]

# The request's type and format, refused with the codes of the vector `report-type-format`.
FormulaSheetTag = Annotated[
    Literal["formula-sheet"],
    WrapValidator(_refuse_as(TYPE_NOT_SUPPORTED, "The report type is not supported.")),
]
RequestedFormat = Annotated[
    ReportFormat,
    WrapValidator(_refuse_as(FORMAT_NOT_SUPPORTED, "The report type has no template for this format.")),
]


class ReportKind(TypedDict):
    """The type and format of a request: the invariant `report-type-format` (app/invariants.py)."""

    type: FormulaSheetTag
    format: RequestedFormat


class UserRef(CamelModel):
    """A person named on the sheet, as formula-maker names them."""

    id: Uuid
    name: Annotated[str, StringConstraints(min_length=1, max_length=200)]


class SheetLine(CamelModel):
    """One formula line of the sheet; one raw material with one mass."""

    model_config = ConfigDict(extra="forbid")
    raw_material_code: Annotated[str, StringConstraints(pattern=r"^S-[0-9]{3,}$")]
    trade_name: Annotated[str, StringConstraints(min_length=1)]
    inci_names: Annotated[list[Annotated[str, StringConstraints(min_length=1)]], Field(min_length=1)]
    share: Share
    qs: Flag
    mass: Mass


class Phase(CamelModel):
    """One phase of the formula with its lines."""

    model_config = ConfigDict(extra="forbid")
    letter: PhaseLetter
    description: str
    lines: Annotated[list[SheetLine], Field(min_length=1)]


class Deviation(CamelModel):
    """An accepted deviation from an internal limit."""

    model_config = ConfigDict(extra="forbid")
    inci: Annotated[str, StringConstraints(min_length=1)]
    ingredient_total: Share
    decided_by: UserRef
    decided_at: Moment


class Supersession(CamelModel):
    """The version that replaced a superseded one, and when."""

    model_config = ConfigDict(extra="forbid")
    version_number: Version
    approved_at: Moment


class FormulaSheet(CamelModel):
    """The data of the formula sheet report type: formula-maker's `FormulaSheet`."""

    model_config = ConfigDict(extra="forbid")
    formula_number: FormulaNumber
    formula_name: Annotated[str, StringConstraints(min_length=1)]
    version_number: Version
    product_type: ProductType
    batch_size: BatchSize
    superseded_by: Supersession | None
    phases: Annotated[list[Phase], Field(min_length=1)]
    total_share: Share
    total_mass: Mass
    deviations: list[Deviation]
    approved_by: UserRef
    approved_at: Moment


class FormulaSheetReportRequest(CamelModel):
    """A formula sheet report in PDF or CSV."""

    model_config = ConfigDict(extra="forbid")
    type: FormulaSheetTag
    format: RequestedFormat
    data: FormulaSheet


class ReportRequest(FormulaSheetReportRequest):
    """A report to render, one schema per report type chosen by `type` (FR-05, BR-04).

    Contract v1 has one type, so the request validates as `FormulaSheetReportRequest`; the
    exported schema is the canon's `oneOf` with the discriminator, ready for `bom` (FR-13).
    """

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        # The generator itself, not `handler`, turns a model into a `$ref` to its component.
        generator = handler.generate_json_schema  # type: ignore[attr-defined]
        sheet: dict[str, Any] = generator.generate_inner(FormulaSheetReportRequest.__pydantic_core_schema__)
        return {
            "oneOf": [sheet],
            "discriminator": {"propertyName": "type", "mapping": {"formula-sheet": sheet["$ref"]}},
        }


class ReportMetadata(CamelModel):
    """A report without its file; the consumer is not exposed (FR-03, FR-04)."""

    id: Annotated[uuid.UUID, Field(json_schema_extra={"readOnly": True})]
    type: ReportType
    format: ReportFormat
    template_version: TemplateVersion
    created_at: datetime.datetime
    expires_at: datetime.datetime
