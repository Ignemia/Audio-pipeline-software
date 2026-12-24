"""A large GRU trains in parts: the same answers and gradients as in one go."""

import pytest

from tools.vad_training.gru_stack import GruStack

torch = pytest.importorskip("torch")


def test_parts_change_memory_not_results(monkeypatch: pytest.MonkeyPatch) -> None:
    """With a tiny budget the step is split; answers and gradients stay."""
    try:
        if not torch.cuda.is_available():
            pytest.skip("the split is only used on a graphics card")
        torch.manual_seed(1)
        stack = GruStack(torch, (8, 8), 0.0, "cuda")
        stack.m_practise(True)
        sound = torch.randn(6, 20, 16, device="cuda")
        found = []
        for budget in (10**9, 32):
            monkeypatch.setattr(GruStack, "STEP_BUDGET", budget)
            for value in stack.m_parameters():
                value.grad = None
            answers = stack.m_forward(sound)
            answers.square().mean().backward()
            found.append((answers.detach(), [value.grad.clone() for value in stack.m_parameters()]))
        assert torch.allclose(found[0][0], found[1][0], atol=1e-3)
        for whole, split in zip(found[0][1], found[1][1], strict=True):
            assert torch.allclose(whole, split, atol=1e-3)
    except Exception:
        raise
    finally:
        pass
