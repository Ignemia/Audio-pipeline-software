"""Value domains for tolerant settings import, referenced symbolically from their owners.

Plan: docs/plans/settings_export_import_plan.html (View S21A-IMP-DATA). Every bound here NAMES the
constant that already owns it (``GateConstants.MIN_THRESH_DB``, ``BufferSizePreset`` members,
``DspBaseConstants.MIN_SAMPLE_RATE`` ...), following the precedent already in the limiter package,
where ``MIN_CEILING_DB = LevelStageConstants.LIMITER_MIN_CEILING_DB``. Each bound therefore keeps
exactly one home.

Parameters of nodes that are still passthrough stubs (``denoise``, ``hpf``, ``eq``, ``anc_input``,
``anc_filter``) publish no validation schema yet — ``AudioNode.validate_parameter`` accepts them
with ``DspBaseConstants.MSG_NO_SCHEMA`` — so their domain is derived from the factory default
value's type: the import still refuses wrong types but cannot claim a range nobody published.

Policy (binding product decision): continuous numeric domains CLAMP into the owning interval and
are reported ``clamped``; discrete domains (block size, modes, enums, booleans) REJECT instead of
snapping, because rounding 96 up to 128 would silently change latency.
"""

from enum import Enum
from typing import ClassVar

from src.audio.engine import BufferSizePreset
from src.config.schema import (
    DefaultSettingsFactory,
    HardwareTier,
    NumericClampHelper,
    OverarchingPresetId,
    SettingsJsonKeys,
    SettingsSchemaConstants,
)
from src.dsp_core import DspBaseConstants, NodeConfigMode, NodeIds
from src.dsp_nodes.aec import AecConstants, AecDelayMode, AecParamKeys
from src.dsp_nodes.compressor import CompressorConstants, CompressorDetectMode, CompressorParamKeys
from src.dsp_nodes.gate import GateConstants, GateDetectMode, GateParamKeys
from src.dsp_nodes.io_common import IoNodeConstants, IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys, LimiterReactionMode
from src.dsp_output_controls import LevelStageConstants


class ImportFieldKind(Enum):
    """Shape of an accepted value space; decides parse, clamp, and the bad-type wording."""

    FLOAT_RANGE = "float"
    INT_RANGE = "int"
    BOOL = "bool"
    ENUM = "enum"
    STRING = "string"
    NUMBER_LIST = "number_list"


class ImportDomainMessages:
    """Reason and bound wording templates rendered into report entries."""

    BOUNDS_TEMPLATE: str = "[{lo}, {hi}]"
    MEMBERS_TEMPLATE: str = "{members}"
    UNBOUNDED_TEMPLATE: str = "the supported range"
    MEMBER_JOINER: str = ", "
    NUMERIC_EXPECTED: str = "Expected a finite number"
    INTEGER_EXPECTED: str = "Expected a finite integer"
    BOOLEAN_EXPECTED: str = "Expected true or false"
    STRING_EXPECTED: str = "Expected a text string"
    LIST_EXPECTED: str = "Expected a non-empty list of finite numbers"
    ENUM_EXPECTED: str = "Expected one of the supported values"


class ImportFieldDomain:
    """Immutable description of one accepted value space with parse, bound, and clamp behaviour."""

    def __init__(
        self,
        kind: ImportFieldKind,
        minimum: float | None = None,
        maximum: float | None = None,
        members: tuple[object, ...] = (),
        allows_none: bool = False,
    ) -> None:
        self._kind: ImportFieldKind = kind
        self._minimum: float | None = minimum
        self._maximum: float | None = maximum
        self._members: tuple[object, ...] = tuple(members)
        self._allows_none: bool = allows_none

    @classmethod
    def float_range(
        cls,
        minimum: float | None = None,
        maximum: float | None = None,
        allows_none: bool = False,
    ) -> "ImportFieldDomain":
        """Build an inclusive continuous interval (unbounded on a side left as None)."""
        return cls(
            kind=ImportFieldKind.FLOAT_RANGE,
            minimum=minimum,
            maximum=maximum,
            allows_none=allows_none,
        )

    @classmethod
    def int_range(
        cls,
        minimum: int | None = None,
        maximum: int | None = None,
        allows_none: bool = False,
    ) -> "ImportFieldDomain":
        """Build an inclusive integer interval."""
        return cls(
            kind=ImportFieldKind.INT_RANGE,
            minimum=float(minimum) if minimum is not None else None,
            maximum=float(maximum) if maximum is not None else None,
            allows_none=allows_none,
        )

    @classmethod
    def boolean(cls) -> "ImportFieldDomain":
        """Build a strict boolean domain (bool-only, so 1 and 'true' are rejected)."""
        return cls(kind=ImportFieldKind.BOOL)

    @classmethod
    def text(cls, allows_none: bool = False) -> "ImportFieldDomain":
        """Build a text domain, optionally nullable as active_preset and device index are."""
        return cls(kind=ImportFieldKind.STRING, allows_none=allows_none)

    @classmethod
    def number_list(cls) -> "ImportFieldDomain":
        """Build a list-of-finite-numbers domain (EQ band arrays)."""
        return cls(kind=ImportFieldKind.NUMBER_LIST)

    @classmethod
    def enumerated(cls, members: tuple[object, ...]) -> "ImportFieldDomain":
        """Build a discrete domain that rejects anything outside its member set."""
        return cls(kind=ImportFieldKind.ENUM, members=members)

    @classmethod
    def of_enum(cls, enum_class: type[Enum]) -> "ImportFieldDomain":
        """Build a discrete domain whose members ARE the owning Enum's values."""
        return cls.enumerated(tuple(member.value for member in enum_class))

    @classmethod
    def from_default_value(cls, default: object) -> "ImportFieldDomain | None":
        """Derive a type-only domain from a factory default value (passthrough stub nodes)."""
        if isinstance(default, bool):
            return cls.boolean()
        if isinstance(default, (int, float)):
            return cls.float_range()
        if isinstance(default, str):
            return cls.text()
        if isinstance(default, (list, tuple)):
            return cls.number_list()
        return None

    def get_kind(self) -> ImportFieldKind:
        """Return the value shape this domain accepts."""
        return self._kind

    def allows_null(self) -> bool:
        """Return True when an explicit null is an accepted value."""
        return self._allows_none

    def is_numeric(self) -> bool:
        """Return True when continuous clamping applies to this domain."""
        return self._kind in (ImportFieldKind.FLOAT_RANGE, ImportFieldKind.INT_RANGE)

    def is_discrete(self) -> bool:
        """Return True when out-of-domain values must be rejected instead of snapped."""
        return self._kind in (
            ImportFieldKind.BOOL,
            ImportFieldKind.ENUM,
            ImportFieldKind.STRING,
            ImportFieldKind.NUMBER_LIST,
        )

    def is_enumerated(self) -> bool:
        """Return True when membership (not a numeric range) defines the domain."""
        return self._kind == ImportFieldKind.ENUM

    def get_members(self) -> tuple[object, ...]:
        """Return the enumerated member values."""
        return self._members

    def get_bounds(self) -> tuple[float, float] | None:
        """Return the inclusive interval, or None when the domain publishes no bound."""
        if not self.is_numeric():
            return None
        if self._minimum is None or self._maximum is None:
            return None
        return (self._minimum, self._maximum)

    def parse(self, raw: object) -> object | None:
        """Coerce a raw value into this domain's Python shape; None when the shape is wrong.

        An explicit null always reports as unparsable here; the caller consults
        :meth:`allows_null` first so a nullable field can still accept null.
        """
        if raw is None:
            return None
        if self._kind == ImportFieldKind.BOOL:
            return raw if isinstance(raw, bool) else None
        if self._kind == ImportFieldKind.INT_RANGE:
            return NumericClampHelper.parse_int(raw)
        if self._kind == ImportFieldKind.FLOAT_RANGE:
            return NumericClampHelper.parse_float(raw)
        if self._kind == ImportFieldKind.STRING:
            return raw.strip() if isinstance(raw, str) else None
        if self._kind == ImportFieldKind.NUMBER_LIST:
            return self._parse_number_list(raw)
        return self._parse_member(raw)

    def _parse_number_list(self, raw: object) -> list[float] | None:
        """Parse a homogeneous finite-number list, refusing any non-numeric element."""
        if not isinstance(raw, (list, tuple)) or not raw:
            return None
        values: list[float] = []
        for item in raw:
            parsed = NumericClampHelper.parse_float(item)
            if parsed is None:
                return None
            values.append(parsed)
        return values

    def _parse_member(self, raw: object) -> object | None:
        """Match an enumerated member and return its canonical value.

        Text members match case-insensitively (exactly as the owning node's ``try_from_str``
        does); numeric members also accept numeric text, because a hand-edited file legitimately
        writes ``"128"`` for a block size.
        """
        if not self._members:
            return None
        if all(isinstance(member, str) for member in self._members):
            if not isinstance(raw, str):
                return None
            norm = raw.strip().lower()
            for member in self._members:
                if str(member).lower() == norm:
                    return member
            return None
        parsed = NumericClampHelper.parse_int(raw)
        if parsed is None:
            return None
        for member in self._members:
            if isinstance(member, int) and member == parsed:
                return member
        return None

    def is_in_domain(self, value: object) -> bool:
        """Return True when an already-parsed value sits inside the domain."""
        if value is None:
            return self._allows_none
        bounds = self.get_bounds()
        if bounds is not None and isinstance(value, (int, float)) and not isinstance(value, bool):
            return bounds[0] <= float(value) <= bounds[1]
        return True

    def clamp(self, value: object) -> object:
        """Snap a parsed numeric value into the inclusive interval; pass others through."""
        bounds = self.get_bounds()
        if bounds is None or not isinstance(value, (int, float)) or isinstance(value, bool):
            return value
        if self._kind == ImportFieldKind.INT_RANGE:
            return NumericClampHelper.clamp_int(int(value), int(bounds[0]), int(bounds[1]))
        return NumericClampHelper.clamp_float(float(value), bounds[0], bounds[1])

    def describe_bounds(self) -> str:
        """Return the short bound description rendered into a clamped or rejected reason."""
        bounds = self.get_bounds()
        if bounds is not None:
            return ImportDomainMessages.BOUNDS_TEMPLATE.format(lo=bounds[0], hi=bounds[1])
        if self._kind == ImportFieldKind.ENUM:
            return ImportDomainMessages.MEMBERS_TEMPLATE.format(
                members=", ".join(str(member) for member in self._members)
            )
        return ImportDomainMessages.UNBOUNDED_TEMPLATE

    def describe_expected_type(self) -> str:
        """Return the wording naming the value shape this domain accepts."""
        if self._kind == ImportFieldKind.FLOAT_RANGE:
            return ImportDomainMessages.NUMERIC_EXPECTED
        if self._kind == ImportFieldKind.INT_RANGE:
            return ImportDomainMessages.INTEGER_EXPECTED
        if self._kind == ImportFieldKind.BOOL:
            return ImportDomainMessages.BOOLEAN_EXPECTED
        if self._kind == ImportFieldKind.STRING:
            return ImportDomainMessages.STRING_EXPECTED
        if self._kind == ImportFieldKind.NUMBER_LIST:
            return ImportDomainMessages.LIST_EXPECTED
        return ImportDomainMessages.ENUM_EXPECTED


class SettingsValueDomainConstants:
    """Domain tables for global fields, node control keys, and every node parameter."""

    NODE_POSITION_DOMAIN: ClassVar[ImportFieldDomain] = ImportFieldDomain.float_range(
        minimum=SettingsSchemaConstants.MIN_NODE_POS_COORD,
        maximum=SettingsSchemaConstants.MAX_NODE_POS_COORD,
    )
    CONFIG_MODE_MEMBERS: ClassVar[tuple[object, ...]] = (
        NodeConfigMode.BASIC.value,
        NodeConfigMode.ADVANCED.value,
    )
    GATE_DB_DOMAIN: ClassVar[ImportFieldDomain] = ImportFieldDomain.float_range(
        GateConstants.MIN_THRESH_DB, GateConstants.MAX_THRESH_DB
    )
    PERCENT_DOMAIN: ClassVar[ImportFieldDomain] = ImportFieldDomain.float_range(
        AecConstants.MIN_AEC_STRENGTH, AecConstants.MAX_AEC_STRENGTH
    )
    IO_GAIN_DOMAIN: ClassVar[ImportFieldDomain] = ImportFieldDomain.float_range(
        IoNodeConstants.MIN_GAIN_DB, IoNodeConstants.MAX_GAIN_DB
    )
    IO_SMOOTH_DOMAIN: ClassVar[ImportFieldDomain] = ImportFieldDomain.float_range(
        IoNodeConstants.MIN_SMOOTH_MS, IoNodeConstants.MAX_SMOOTH_MS
    )
    GLOBAL_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        SettingsJsonKeys.APP_MODE: ImportFieldDomain.enumerated(CONFIG_MODE_MEMBERS),
        SettingsJsonKeys.ACTIVE_OVERARCHING: ImportFieldDomain.of_enum(OverarchingPresetId),
        SettingsJsonKeys.HARDWARE_TIER: ImportFieldDomain.of_enum(HardwareTier),
        SettingsJsonKeys.INPUT_DEVICE_NAME: ImportFieldDomain.text(),
        SettingsJsonKeys.INPUT_DEVICE_HOST_API: ImportFieldDomain.text(),
        SettingsJsonKeys.INPUT_DEVICE_INDEX: ImportFieldDomain.int_range(allows_none=True),
        SettingsJsonKeys.MONITOR_DEVICE_NAME: ImportFieldDomain.text(),
        SettingsJsonKeys.BUFFER_SIZE: ImportFieldDomain.of_enum(BufferSizePreset),
        SettingsJsonKeys.SAMPLE_RATE: ImportFieldDomain.int_range(
            minimum=DspBaseConstants.MIN_SAMPLE_RATE,
            maximum=DspBaseConstants.MAX_SAMPLE_RATE,
        ),
        SettingsJsonKeys.MIC_ALIAS: ImportFieldDomain.text(),
        SettingsJsonKeys.PHONES_ALIAS: ImportFieldDomain.text(),
        SettingsJsonKeys.BUFFER_ALIAS: ImportFieldDomain.of_enum(BufferSizePreset),
    }
    NODE_CONTROL_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        SettingsJsonKeys.ENABLED: ImportFieldDomain.boolean(),
        SettingsJsonKeys.BYPASSED: ImportFieldDomain.boolean(),
        SettingsJsonKeys.MODE: ImportFieldDomain.enumerated(CONFIG_MODE_MEMBERS),
        SettingsJsonKeys.ACTIVE_PRESET: ImportFieldDomain.text(allows_none=True),
    }
    GATE_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        GateParamKeys.THRESH: GATE_DB_DOMAIN,
        GateParamKeys.CLOSE_THRESH: GATE_DB_DOMAIN,
        GateParamKeys.ATTACK: ImportFieldDomain.float_range(
            GateConstants.MIN_ATTACK_MS, GateConstants.MAX_ATTACK_MS
        ),
        GateParamKeys.HOLD: ImportFieldDomain.float_range(
            GateConstants.MIN_HOLD_MS, GateConstants.MAX_HOLD_MS
        ),
        GateParamKeys.RELEASE: ImportFieldDomain.float_range(
            GateConstants.MIN_RELEASE_MS, GateConstants.MAX_RELEASE_MS
        ),
        GateParamKeys.FLOOR: ImportFieldDomain.float_range(
            GateConstants.MIN_FLOOR_DB, GateConstants.MAX_FLOOR_DB
        ),
        GateParamKeys.DETECT_MODE: ImportFieldDomain.of_enum(GateDetectMode),
        GateParamKeys.RMS_WINDOW_MS: ImportFieldDomain.float_range(
            GateConstants.MIN_RMS_WINDOW_MS, GateConstants.MAX_RMS_WINDOW_MS
        ),
        GateParamKeys.SIDECHAIN_ENABLED: ImportFieldDomain.boolean(),
        GateParamKeys.SIDECHAIN_HPF_HZ: ImportFieldDomain.float_range(
            GateConstants.MIN_SIDECHAIN_HPF_HZ, GateConstants.MAX_SIDECHAIN_HPF_HZ
        ),
        GateParamKeys.SIDECHAIN_LPF_HZ: ImportFieldDomain.float_range(
            GateConstants.MIN_SIDECHAIN_LPF_HZ, GateConstants.MAX_SIDECHAIN_LPF_HZ
        ),
        GateParamKeys.AUTO_FLOOR_MARGIN: ImportFieldDomain.boolean(),
    }
    AEC_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        AecParamKeys.CANCEL_SPEAKER_LOOP: ImportFieldDomain.boolean(),
        AecParamKeys.REF_DEVICE: ImportFieldDomain.text(),
        AecParamKeys.AEC_STRENGTH: PERCENT_DOMAIN,
        AecParamKeys.TAIL_MS: ImportFieldDomain.float_range(
            AecConstants.MIN_TAIL_MS, AecConstants.MAX_TAIL_MS
        ),
        AecParamKeys.DELAY_MODE: ImportFieldDomain.of_enum(AecDelayMode),
        AecParamKeys.MANUAL_DELAY_MS: ImportFieldDomain.float_range(
            AecConstants.MIN_DELAY_MS, AecConstants.MAX_DELAY_MS
        ),
        AecParamKeys.STEP_SIZE: ImportFieldDomain.float_range(
            AecConstants.MIN_STEP_SIZE, AecConstants.MAX_STEP_SIZE
        ),
        AecParamKeys.DTD_SENSITIVITY: ImportFieldDomain.float_range(
            AecConstants.MIN_DTD_SENS, AecConstants.MAX_DTD_SENS
        ),
        AecParamKeys.RES_DEPTH_DB: ImportFieldDomain.float_range(
            AecConstants.MIN_RES_DEPTH_DB, AecConstants.MAX_RES_DEPTH_DB
        ),
        AecParamKeys.GAIN_FLOOR_DB: ImportFieldDomain.float_range(
            AecConstants.MIN_GAIN_FLOOR_DB, AecConstants.MAX_GAIN_FLOOR_DB
        ),
        AecParamKeys.DEREVERB_ENABLED: ImportFieldDomain.boolean(),
        AecParamKeys.DEREVERB_STRENGTH: ImportFieldDomain.float_range(
            AecConstants.MIN_DEREVERB_STRENGTH, AecConstants.MAX_DEREVERB_STRENGTH
        ),
        AecParamKeys.ROOM_RT60_MS: ImportFieldDomain.float_range(
            AecConstants.MIN_RT60_MS, AecConstants.MAX_RT60_MS
        ),
        AecParamKeys.EARLY_REFLECT_MS: ImportFieldDomain.float_range(
            AecConstants.MIN_EARLY_REFLECT_MS, AecConstants.MAX_EARLY_REFLECT_MS
        ),
        AecParamKeys.DIVERGENCE_GUARD: ImportFieldDomain.boolean(),
    }
    COMPRESSOR_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        CompressorParamKeys.THRESH: ImportFieldDomain.float_range(
            CompressorConstants.MIN_THRESH_DB, CompressorConstants.MAX_THRESH_DB
        ),
        CompressorParamKeys.RATIO: ImportFieldDomain.float_range(
            CompressorConstants.MIN_RATIO, CompressorConstants.MAX_RATIO
        ),
        CompressorParamKeys.KNEE: ImportFieldDomain.float_range(
            CompressorConstants.MIN_KNEE_DB, CompressorConstants.MAX_KNEE_DB
        ),
        CompressorParamKeys.ATTACK: ImportFieldDomain.float_range(
            CompressorConstants.MIN_ATTACK_MS, CompressorConstants.MAX_ATTACK_MS
        ),
        CompressorParamKeys.RELEASE: ImportFieldDomain.float_range(
            CompressorConstants.MIN_RELEASE_MS, CompressorConstants.MAX_RELEASE_MS
        ),
        CompressorParamKeys.LOOKAHEAD: ImportFieldDomain.float_range(
            CompressorConstants.MIN_LOOKAHEAD_MS, CompressorConstants.MAX_LOOKAHEAD_MS
        ),
        CompressorParamKeys.MAKEUP: ImportFieldDomain.float_range(
            CompressorConstants.MIN_MAKEUP_DB, CompressorConstants.MAX_MAKEUP_DB
        ),
        CompressorParamKeys.WHISPER_BOOST: ImportFieldDomain.float_range(
            CompressorConstants.MIN_WHISPER_BOOST_DB, CompressorConstants.MAX_WHISPER_BOOST_DB
        ),
        CompressorParamKeys.YELL_TAME: ImportFieldDomain.float_range(
            CompressorConstants.MIN_YELL_TAME_PCT, CompressorConstants.MAX_YELL_TAME_PCT
        ),
        CompressorParamKeys.TARGET_VOL: ImportFieldDomain.float_range(
            CompressorConstants.MIN_TARGET_VOL_DB, CompressorConstants.MAX_TARGET_VOL_DB
        ),
        CompressorParamKeys.DETECT_MODE: ImportFieldDomain.of_enum(CompressorDetectMode),
        CompressorParamKeys.RMS_WINDOW_MS: ImportFieldDomain.float_range(
            CompressorConstants.MIN_RMS_WINDOW_MS, CompressorConstants.MAX_RMS_WINDOW_MS
        ),
        CompressorParamKeys.SIDECHAIN_HPF_HZ: ImportFieldDomain.float_range(
            CompressorConstants.MIN_SIDECHAIN_HPF_HZ, CompressorConstants.MAX_SIDECHAIN_HPF_HZ
        ),
        CompressorParamKeys.AUTO_RELEASE: ImportFieldDomain.boolean(),
    }
    LIMITER_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        LimiterParamKeys.CEILING: ImportFieldDomain.float_range(
            LimiterConstants.MIN_CEILING_DB, LimiterConstants.MAX_CEILING_DB
        ),
        LimiterParamKeys.RELEASE: ImportFieldDomain.float_range(
            LimiterConstants.MIN_RELEASE_MS, LimiterConstants.MAX_RELEASE_MS
        ),
        LimiterParamKeys.LOOKAHEAD: ImportFieldDomain.float_range(
            LimiterConstants.MIN_LOOKAHEAD_MS, LimiterConstants.MAX_LOOKAHEAD_MS
        ),
        LimiterParamKeys.HOLD_MS: ImportFieldDomain.float_range(
            LimiterConstants.MIN_HOLD_MS, LimiterConstants.MAX_HOLD_MS
        ),
        LimiterParamKeys.REACTION_MODE: ImportFieldDomain.of_enum(LimiterReactionMode),
        LimiterParamKeys.TRUE_PEAK: ImportFieldDomain.boolean(),
        LimiterParamKeys.AUTO_RELEASE: ImportFieldDomain.boolean(),
    }
    INPUT_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        IoNodeParamKeys.DEV: ImportFieldDomain.text(),
        IoNodeParamKeys.TRIM: IO_GAIN_DOMAIN,
        IoNodeParamKeys.DC_BLOCK: ImportFieldDomain.boolean(),
        IoNodeParamKeys.PHASE_INVERT: ImportFieldDomain.boolean(),
        IoNodeParamKeys.GAIN_SMOOTH_MS: IO_SMOOTH_DOMAIN,
    }
    OUTPUT_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        IoNodeParamKeys.DEV: ImportFieldDomain.text(),
        IoNodeParamKeys.DEST: ImportFieldDomain.text(),
        IoNodeParamKeys.GAIN: IO_GAIN_DOMAIN,
        IoNodeParamKeys.OUTPUT_CAP: ImportFieldDomain.float_range(
            LevelStageConstants.MIN_CAP_DB, LevelStageConstants.MAX_CAP_DB
        ),
        IoNodeParamKeys.GAIN_SMOOTH_MS: IO_SMOOTH_DOMAIN,
    }
    OWNED_NODE_FIELDS: ClassVar[dict[str, dict[str, ImportFieldDomain]]] = {
        NodeIds.INPUT: INPUT_FIELDS,
        NodeIds.AEC: AEC_FIELDS,
        NodeIds.GATE: GATE_FIELDS,
        NodeIds.COMP: COMPRESSOR_FIELDS,
        NodeIds.LIMITER: LIMITER_FIELDS,
        NodeIds.OUTPUT: OUTPUT_FIELDS,
    }


class SettingsValueDomainResolver:
    """Maps a settings path to the value space already owned by a node or model."""

    def resolve_node_field(self, node_id: str, key: str) -> ImportFieldDomain | None:
        """Return the domain for one node parameter, deriving it for passthrough stub nodes."""
        owned = SettingsValueDomainConstants.OWNED_NODE_FIELDS.get(node_id)
        if owned is not None:
            domain = owned.get(key)
            if domain is not None:
                return domain
        return self._derive_from_default(node_id, key)

    def _derive_from_default(self, node_id: str, key: str) -> ImportFieldDomain | None:
        """Fall back to the factory default value's type when no node publishes the bound."""
        defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS.get(node_id)
        if not isinstance(defaults, dict) or key not in defaults:
            return None
        return ImportFieldDomain.from_default_value(defaults[key])

    def resolve_global_field(self, key: str) -> ImportFieldDomain | None:
        """Return the domain for one global settings field (legacy aliases included)."""
        return SettingsValueDomainConstants.GLOBAL_FIELDS.get(key)

    def resolve_node_control(self, key: str) -> ImportFieldDomain | None:
        """Return the domain for a node-level control key (enabled, bypassed, mode, preset)."""
        return SettingsValueDomainConstants.NODE_CONTROL_FIELDS.get(key)

    def resolve_position_field(self, key: str) -> ImportFieldDomain | None:
        """Return the canvas coordinate domain for an 'x' or 'y' key."""
        if key in (SettingsJsonKeys.X, SettingsJsonKeys.Y):
            return SettingsValueDomainConstants.NODE_POSITION_DOMAIN
        return None

    def get_covered_node_keys(self) -> frozenset[str]:
        """Return every 'node_id.param' key the resolver can classify (drift-guard surface)."""
        covered: set[str] = set()
        for node_id, params in DefaultSettingsFactory.DEFAULT_NODE_PARAMS.items():
            for key in params:
                if self.resolve_node_field(node_id, str(key)) is not None:
                    covered.add(f"{node_id}.{key}")
        return frozenset(covered)

    def get_owned_node_ids(self) -> frozenset[str]:
        """Return node ids whose bounds are published by their own constants package."""
        return frozenset(SettingsValueDomainConstants.OWNED_NODE_FIELDS.keys())


__all__ = [
    "ImportFieldKind",
    "ImportDomainMessages",
    "ImportFieldDomain",
    "SettingsValueDomainConstants",
    "SettingsValueDomainResolver",
]
