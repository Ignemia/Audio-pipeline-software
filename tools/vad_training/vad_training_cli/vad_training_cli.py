"""Command line of the ResonantVAD-CNN toolchain: attribution, train, export, benchmark, smoke."""

import argparse
import json
import tempfile
from pathlib import Path

from src.dsp_nodes.speech_gate import ResonantCnnRunner
from tools.vad_training.dataset_manifest import DatasetManifest
from tools.vad_training.onnx_exporter import OnnxExporter
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.synthetic_energy_runner import SyntheticEnergyRunner
from tools.vad_training.synthetic_vad_corpus import SyntheticVadCorpus
from tools.vad_training.teacher_labeler import TeacherLabeler
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.vad_benchmark import VadBenchmark
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_trainer import VadTrainer
from tools.vad_training.vad_training_constants import VadTrainingConstants


class VadTrainingCli:
    """Thin orchestration only; every step is a unit-tested class."""

    EXIT_NOT_ACCEPTED: int = 3

    @staticmethod
    def s_Main(argv: list[str] | None = None) -> int:
        """Run the selected command; returns a process exit code."""
        try:
            parser = argparse.ArgumentParser(prog="vad_training", description=__doc__)
            sub = parser.add_subparsers(dest="command", required=True)
            att = sub.add_parser("attribution", help="write ATTRIBUTION.md of shippable clips")
            att.add_argument("--manifest", required=True)
            att.add_argument("--out", default="ATTRIBUTION.md")
            for name in ("train", "smoke"):
                cmd = sub.add_parser(name)
                cmd.add_argument("--epochs", type=int, default=2 if name == "smoke" else 30)
                # None: a temporary folder
                folder = None if name == "smoke" else VadTrainingConstants.CHECKPOINT_DIR
                cmd.add_argument("--out-dir", default=folder)
                cmd.add_argument("--device", default="cpu")
                if name == "train":
                    cmd.add_argument("--manifest", required=True)
            exp = sub.add_parser("export")
            exp.add_argument("--ckpt", required=True)
            exp.add_argument("--out", default=ResonantCnnRunner.s_DefaultModelPath())
            bench = sub.add_parser("benchmark")
            bench.add_argument("--model", required=True)
            bench.add_argument("--manifest", required=True)
            args = parser.parse_args(argv)
            return VadTrainingCli.c_Dispatch(args)
        except SystemExit as exc:
            return exc.code if isinstance(exc.code, int) else 2
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return 1
        finally:
            pass

    @staticmethod
    def c_Dispatch(args: argparse.Namespace) -> int:
        """Route a parsed command line to its step."""
        try:
            if args.command == "attribution":
                manifest = DatasetManifest()
                loaded = manifest.m_load(Path(args.manifest))
                if loaded.m_is_err():
                    print(loaded.m_get_message())
                    return 1
                return 0 if manifest.m_write_attribution(Path(args.out)) else 1
            if args.command == "export":
                res = OnnxExporter(TorchModuleHost()).m_export(Path(args.ckpt), Path(args.out))
                print(res.m_get_message())
                return 0 if res.m_is_ok() else 1
            if args.command == "benchmark":
                manifest = DatasetManifest()
                loaded = manifest.m_load(Path(args.manifest))
                if loaded.m_is_err():
                    print(loaded.m_get_message())
                    return 1
                labeler = TeacherLabeler()
                test = VadDataset(manifest.m_iter_all(), "test", labeler)
                bench = VadBenchmark().m_run(Path(args.model), test)
                report = bench.m_get_data()
                if bench.m_is_err() or report is None:
                    print(bench.m_get_message())
                    return 1
                print(json.dumps(report, indent=2, sort_keys=True))
                print(bench.m_get_message())
                accepted = VadBenchmark().m_check_acceptance(report)
                print(f"acceptance: {accepted.m_get_message()}")
                return 0 if accepted.m_is_ok() else VadTrainingCli.EXIT_NOT_ACCEPTED
            return VadTrainingCli.c_TrainFlow(args)
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return 1
        finally:
            pass

    @staticmethod
    def c_TrainFlow(args: argparse.Namespace) -> int:
        """Run train or smoke; a smoke run without --out-dir leaves nothing behind."""
        try:
            if args.out_dir:
                return VadTrainingCli.c_TrainInto(args, Path(args.out_dir))
            with tempfile.TemporaryDirectory(
                prefix=VadTrainingConstants.SMOKE_DIR_PREFIX, ignore_cleanup_errors=True
            ) as temporary:
                return VadTrainingCli.c_TrainInto(args, Path(temporary))
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return 1
        finally:
            pass

    @staticmethod
    def c_TrainInto(args: argparse.Namespace, work: Path) -> int:
        """train (real manifest, Silero teacher) or smoke (synthetic corpus, energy teacher)."""
        try:
            smoke = args.command == "smoke"
            manifest = DatasetManifest()
            if smoke:
                manifest, _ = SyntheticVadCorpus().m_write(work / "corpus")
            else:
                loaded = manifest.m_load(Path(args.manifest))
                if loaded.m_is_err():
                    print(loaded.m_get_message())
                    return 1
            entries = manifest.m_iter_shippable()
            labeler = TeacherLabeler(SyntheticEnergyRunner() if smoke else None)
            host = TorchModuleHost()
            model = ResonantVadCnn(host)
            if model.m_build().m_is_err():
                print("torch is not installed: use the training venv (requirements-training.txt)")
                return 1
            trainer = VadTrainer(
                host,
                model,
                VadDataset(entries, "train", labeler, items_per_entry=2 if smoke else 1),
                VadDataset(entries, "val", labeler),
                work,
                device=args.device,
                batch_size=4 if smoke else VadTrainingConstants.DEFAULT_BATCH_SIZE,
            )
            trained = trainer.m_train(args.epochs)
            print(trained.m_get_message(), trained.m_get_data())
            if trained.m_is_err() or not smoke:
                return 0 if trained.m_is_ok() else 1
            onnx_path = work / "resonant_vad_cnn.onnx"
            exported = OnnxExporter(host).m_export(Path(str(trained.m_get_data())), onnx_path)
            print(exported.m_get_message())
            bench = VadBenchmark().m_run(onnx_path, VadDataset(entries, "test", labeler))
            if bench.m_is_err():
                print(bench.m_get_message())
            else:
                print(json.dumps(bench.m_get_data(), indent=2))
            return 0 if exported.m_is_ok() and bench.m_is_ok() else 1
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return 1
        finally:
            pass
