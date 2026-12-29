"""Virtual Output node package.

Directly runnable for offline testing:
    py <path>/virtual_output/__init__.py -i in.wav -o out.wav -p settings.json
"""

import sys
from pathlib import Path

# Direct execution cannot import src.* yet: put the repo root (folder holding pyproject.toml) on
# sys.path first.
if __name__ == "__main__":
    sys.path.insert(
        0,
        str(
            next(
                folder
                for folder in Path(__file__).resolve().parents
                if (folder / "pyproject.toml").is_file()
            )
        ),
    )

from src.dsp_nodes.virtual_output.virtual_output_node import VirtualOutputNode

__all__ = [
    "VirtualOutputNode",
]


if __name__ == "__main__":
    from src.dsp_cli import NodeCliRunner
    from src.dsp_nodes.io_common import IoNodeParamKeys

    sys.exit(NodeCliRunner.s_Run(VirtualOutputNode, sys.argv[1:], IoNodeParamKeys))
