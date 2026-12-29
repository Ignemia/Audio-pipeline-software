"""SettingsApplyService: a replacement with a broken section changes nothing."""

import pytest

from src.dsp_core import StatusCode
from tests.support.output_routing_rig import OutputRoutingRig
from tests.support.strict_refusal_cases import StrictRefusalCases
from tests.support.sync_status_probe import SyncStatusProbe


class TestApplyRefusals:
    """The store keeps its document when a section of the new one cannot be used."""

    @pytest.mark.parametrize(
        ("broken", "message"),
        [case[1:] for case in StrictRefusalCases.CASES],
        ids=[case[0] for case in StrictRefusalCases.CASES],
    )
    def test_a_refused_replacement_leaves_document_and_revision(
        self, broken: dict[str, object], message: str
    ) -> None:
        """The refusal names the broken section; nothing is stored."""
        rig = OutputRoutingRig()
        try:
            before = rig.m_store.m_get_document_snapshot().m_to_dict()
            revision = SyncStatusProbe.s_Revision(rig.m_store.m_get_sync_status())

            refused = rig.m_apply.m_replace({**before, **broken})

            assert refused.m_is_err()
            assert refused.m_get_code() == StatusCode.INVALID_PARAMETER
            assert refused.m_get_message().startswith(message)
            assert rig.m_store.m_get_document_snapshot().m_to_dict() == before
            assert SyncStatusProbe.s_Revision(rig.m_store.m_get_sync_status()) == revision
        except Exception:
            raise
        finally:
            rig.m_close()
