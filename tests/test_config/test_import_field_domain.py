"""Limits of an import value domain."""

from src.config.import_field_domain import ImportFieldDomain


class TestImportFieldDomainLimits:
    """A limit given on one side only is checked on that side."""

    def test_lower_limit_alone_is_checked(self) -> None:
        """Values below the minimum are outside and snap to it; large ones stay."""
        try:
            domain = ImportFieldDomain.s_IntRange(minimum=0)
            assert not domain.m_is_in_domain(-3)
            assert domain.m_is_in_domain(1000)
            assert domain.m_clamp(-3) == 0
            assert domain.m_clamp(1000) == 1000
        except Exception:
            raise
        finally:
            pass

    def test_upper_limit_alone_is_checked(self) -> None:
        """Values above the maximum are outside and snap to it; small ones stay."""
        try:
            domain = ImportFieldDomain.s_FloatRange(maximum=1.5)
            assert not domain.m_is_in_domain(2.0)
            assert domain.m_is_in_domain(-1000.0)
            assert domain.m_clamp(2.0) == 1.5
            assert domain.m_clamp(-1000.0) == -1000.0
        except Exception:
            raise
        finally:
            pass
