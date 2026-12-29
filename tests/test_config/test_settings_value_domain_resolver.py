"""Unit tests for SettingsValueDomainResolver and value-domain drift coverage."""

from src.audio import BufferSizePreset
from src.config import (
    DefaultSettingsFactory,
    IImportFieldDomain,
    ImportFieldDomain,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsValueDomainResolver,
)
from src.config.import_domain_messages import ImportDomainMessages
from src.config.settings_value_domain_constants import SettingsValueDomainConstants
from src.dsp_core import DspBaseConstants, NodeIds
from src.dsp_nodes.compressor import CompressorConstants
from src.dsp_nodes.gate import GateConstants
from tests.support.import_loader_constants import ImportLoaderConstants


class TestSettingsValueDomainResolver:
    """Every DEFAULT_NODE_PARAMS key resolves, so no importable value is an unclamped hole."""

    @staticmethod
    def c_Limits(domain: IImportFieldDomain) -> tuple[object, object]:
        """Return the limits of a number domain: where it clamps the far ends to."""
        try:
            return (domain.m_clamp(-1e12), domain.m_clamp(1e12))
        except Exception:
            raise
        finally:
            pass

    def setup_method(self) -> bool:
        """Instantiate shared SettingsValueDomainResolver under test."""
        try:
            self.m_resolver: SettingsValueDomainResolver = SettingsValueDomainResolver()
            return True
        except Exception:
            raise
        finally:
            pass

    def test_every_default_node_param_resolves_to_a_domain(self) -> None:
        """Verify every parameter key in DEFAULT_NODE_PARAMS has an import domain."""
        try:
            uncovered = [
                f"{node_id}.{key}"
                for node_id, params in DefaultSettingsFactory.DEFAULT_NODE_PARAMS.items()
                for key in params
                if self.m_resolver.m_resolve_node_field(node_id, key) is None
            ]
            assert uncovered == []
        except Exception:
            raise
        finally:
            pass

    def test_every_factory_default_lies_inside_its_import_domain(self) -> None:
        """Verify an import of the factory defaults would neither refuse nor change a value."""
        try:
            outside: list[str] = []
            for node_id, params in DefaultSettingsFactory.DEFAULT_NODE_PARAMS.items():
                for key, default in params.items():
                    domain = self.m_resolver.m_resolve_node_field(node_id, key)
                    assert domain is not None, f"{node_id}.{key}"
                    parsed = domain.m_parse(default)
                    if parsed != default or not domain.m_is_in_domain(parsed):
                        outside.append(f"{node_id}.{key}={default!r}")
            assert outside == []
        except Exception:
            raise
        finally:
            pass

    def test_implemented_nodes_publish_their_own_bounds(self) -> None:
        """Verify implemented DSP nodes expose exact numerical bounds via resolver."""
        try:
            assert frozenset(SettingsValueDomainConstants.OWNED_NODE_FIELDS) == frozenset(
                {
                    NodeIds.INPUT,
                    NodeIds.DENOISE,
                    NodeIds.AEC,
                    NodeIds.GATE,
                    NodeIds.SPEECH_GATE,
                    NodeIds.EQ,
                    NodeIds.HPF,
                    NodeIds.COMP,
                    NodeIds.LIMITER,
                    NodeIds.OUTPUT,
                }
            )
            gate_thresh = self.m_resolver.m_resolve_node_field(NodeIds.GATE, "thresh")
            assert gate_thresh is not None
            assert gate_thresh.m_describe_expected_type() == ImportDomainMessages.NUMERIC_EXPECTED
            assert self.c_Limits(gate_thresh) == (
                GateConstants.MIN_THRESH_DB,
                GateConstants.MAX_THRESH_DB,
            )
            comp_ratio = self.m_resolver.m_resolve_node_field(NodeIds.COMP, "ratio")
            assert comp_ratio is not None
            assert self.c_Limits(comp_ratio) == (
                CompressorConstants.MIN_RATIO,
                CompressorConstants.MAX_RATIO,
            )
            limiter_ceiling = self.m_resolver.m_resolve_node_field(NodeIds.LIMITER, "ceiling")
            assert limiter_ceiling is not None
            assert self.c_Limits(limiter_ceiling) == (-12.0, 0.0)
        except Exception:
            raise
        finally:
            pass

    def test_stub_node_params_are_type_checked_without_invented_bounds(self) -> None:
        """The ANC nodes publish no range yet: only the type of a value is checked."""
        try:
            texts = ImportDomainMessages
            stubs = (NodeIds.ANC_INPUT, NodeIds.ANC_FILTER)
            assert SettingsValueDomainConstants.OWNED_NODE_FIELDS.keys().isdisjoint(stubs)
            for node_id, key, value, wrong, expected in (
                (NodeIds.ANC_INPUT, "trim", -500.0, "loud", texts.NUMERIC_EXPECTED),
                (NodeIds.ANC_FILTER, "strength", 900.0, True, texts.NUMERIC_EXPECTED),
                (NodeIds.ANC_INPUT, "phaseInvert", True, "yes", texts.BOOLEAN_EXPECTED),
                (NodeIds.ANC_FILTER, "filterBand", "Any", 5, texts.STRING_EXPECTED),
            ):
                domain = self.m_resolver.m_resolve_node_field(node_id, key)
                assert domain is not None, f"{node_id}.{key}"
                assert domain.m_describe_expected_type() == expected
                assert domain.m_parse(value) == value and domain.m_clamp(value) == value
                assert domain.m_parse(wrong) is None
        except Exception:
            raise
        finally:
            pass

    def test_equalizer_gains_are_a_list_of_numbers(self) -> None:
        """A list of numbers is taken as floats; anything else is refused."""
        try:
            eq_gains = self.m_resolver.m_resolve_node_field(NodeIds.EQ, "gains")
            assert eq_gains is not None
            assert eq_gains.m_describe_expected_type() == ImportDomainMessages.LIST_EXPECTED
            assert eq_gains.m_parse([-14.0, 1]) == [-14.0, 1.0]
            assert eq_gains.m_parse("nope") is None
        except Exception:
            raise
        finally:
            pass

    def test_denoise_domains(self) -> None:
        """The denoise keys publish exact ranges and choices for tolerant import."""
        try:
            limit = self.m_resolver.m_resolve_node_field(NodeIds.DENOISE, "limit")
            assert limit is not None and self.c_Limits(limit) == (6.0, 60.0)
            model = self.m_resolver.m_resolve_node_field(NodeIds.DENOISE, "model")
            assert model is not None
            assert model.m_parse("dpdfnet8") == "dpdfnet8"
            assert model.m_parse("RNNoise") is None
            policy = self.m_resolver.m_resolve_node_field(NodeIds.DENOISE, "failPolicy")
            assert policy is not None and policy.m_parse("mute") == "mute"
        except Exception:
            raise
        finally:
            pass

    def test_global_and_control_domains_are_discrete_where_required(self) -> None:
        """Verify global buffer_size, sample_rate, node control, and position bounds."""
        try:
            buffer_size = self.m_resolver.m_resolve_global_field(SettingsJsonKeys.BUFFER_SIZE)
            assert buffer_size is not None
            assert buffer_size.m_is_enumerated()
            assert buffer_size.m_parse(str(BufferSizePreset.BALANCED.value)) == (
                BufferSizePreset.BALANCED.value
            )
            assert buffer_size.m_parse(ImportLoaderConstants.OFF_DOMAIN_BUFFER_SIZE) is None
            sample_rate = self.m_resolver.m_resolve_global_field(SettingsJsonKeys.SAMPLE_RATE)
            assert sample_rate is not None
            assert self.c_Limits(sample_rate) == (
                float(DspBaseConstants.DEFAULT_SAMPLE_RATE),
                float(DspBaseConstants.DEFAULT_SAMPLE_RATE),
            )
            preset = self.m_resolver.m_resolve_node_control(SettingsJsonKeys.ACTIVE_PRESET)
            assert preset is not None and preset.m_allows_null()
            enabled = self.m_resolver.m_resolve_node_control(SettingsJsonKeys.ENABLED)
            assert enabled is not None and enabled.m_parse("true") is None
            position = SettingsValueDomainConstants.NODE_POSITION_DOMAIN
            assert position.m_clamp(ImportLoaderConstants.OUT_OF_RANGE_COORD_X) == (
                SettingsSchemaConstants.MAX_NODE_POS_COORD
            )
            assert (
                self.m_resolver.m_resolve_node_field(
                    NodeIds.GATE, ImportLoaderConstants.UNKNOWN_PARAM
                )
                is None
            )
            assert (
                self.m_resolver.m_resolve_node_field(
                    ImportLoaderConstants.UNKNOWN_NODE_ID, "thresh"
                )
                is None
            )
        except Exception:
            raise
        finally:
            pass

    def test_domain_helpers_reject_bool_nan_and_empty_lists(self) -> None:
        """Verify ImportFieldDomain edge validation for booleans, NaNs, and empty arrays."""
        try:
            numeric = ImportFieldDomain.s_FloatRange(-10.0, 10.0)
            assert numeric.m_parse(True) is None
            assert numeric.m_parse(float("nan")) is None
            assert numeric.m_parse(float("inf")) is None
            assert numeric.m_clamp(numeric.m_parse("-40")) == -10.0
            assert numeric.m_describe_bounds() == "[-10.0, 10.0]"
            assert numeric.m_describe_expected_type() == "Expected a finite number"
            assert ImportFieldDomain.s_NumberList().m_parse([]) is None
            assert ImportFieldDomain.s_FromDefaultValue(None) is None
        except Exception:
            raise
        finally:
            pass
