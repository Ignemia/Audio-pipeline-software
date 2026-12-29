"""Command line of the ResonantVAD-CNN toolchain: attribution, train, export, benchmark, smoke."""

import argparse
import json
import tempfile
from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import ResonantCnnConstants, ResonantCnnRunner
from tools.vad_training.benchmark_runner_loader import BenchmarkRunnerLoader
from tools.vad_training.dataset_manifest import DatasetManifest
from tools.vad_training.enums import DatasetSplit
from tools.vad_training.onnx_exporter import OnnxExporter
from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.synthetic_energy_runner import SyntheticEnergyRunner
from tools.vad_training.synthetic_vad_corpus import SyntheticVadCorpus
from tools.vad_training.teacher_labeler import TeacherLabeler
from tools.vad_training.vad_acceptance_gate import VadAcceptanceGate
from tools.vad_training.vad_benchmark import VadBenchmark
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_trainer import VadTrainer
from tools.vad_training.vad_training_constants import VadTrainingConstants


class VadTrainingCli:
    """Thin orchestration only; every step is a unit-tested class."""

    @staticmethod
    def s_Main(argv: list[str] | None = None) -> int:
        """Run the selected command; returns a process exit code."""
        settings = VadTrainingConstants
        try:
            parser = argparse.ArgumentParser(prog="vad_training", description=__doc__)
            sub = parser.add_subparsers(dest="command", required=True)
            att = sub.add_parser("attribution", help="write ATTRIBUTION.md of shippable clips")
            att.add_argument("--manifest", required=True)
            att.add_argument("--out", default="ATTRIBUTION.md")
            for name in ("train", "smoke"):
                cmd = sub.add_parser(name)
                epochs = settings.SMOKE_EPOCHS if name == "smoke" else settings.DEFAULT_EPOCHS
                cmd.add_argument("--epochs", type=int, default=epochs)
                # None: a temporary folder
                folder = None if name == "smoke" else settings.CHECKPOINT_DIR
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
            return exc.code if isinstance(exc.code, int) else settings.EXIT_USAGE
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return settings.EXIT_FAILED
        finally:
            pass

    @staticmethod
    def c_Dispatch(args: argparse.Namespace) -> int:
        """Route a parsed command line to its step."""
        settings = VadTrainingConstants
        try:
            if args.command == "attribution":
                manifest = DatasetManifest()
                loaded = manifest.m_load(Path(args.manifest))
                if loaded.m_is_err():
                    print(loaded.m_get_message())
                    return settings.EXIT_FAILED
                written = manifest.m_write_attribution(Path(args.out))
                return settings.EXIT_OK if written else settings.EXIT_FAILED
            if args.command == "export":
                res = OnnxExporter(OptionalModuleHost()).m_export(Path(args.ckpt), Path(args.out))
                print(res.m_get_message())
                return settings.EXIT_OK if res.m_is_ok() else settings.EXIT_FAILED
            if args.command == "benchmark":
                manifest = DatasetManifest()
                loaded = manifest.m_load(Path(args.manifest))
                if loaded.m_is_err():
                    print(loaded.m_get_message())
                    return settings.EXIT_FAILED
                labeler = TeacherLabeler()
                test = VadDataset(manifest.m_iter_all(), DatasetSplit.TEST, labeler)
                bench = VadTrainingCli.c_Score(Path(args.model), test)
                report = bench.m_get_data()
                if bench.m_is_err() or report is None:
                    print(bench.m_get_message())
                    return settings.EXIT_FAILED
                print(json.dumps(report, indent=2, sort_keys=True))
                print(bench.m_get_message())
                accepted = VadAcceptanceGate.s_Check(report)
                print(f"acceptance: {accepted.m_get_message()}")
                return settings.EXIT_OK if accepted.m_is_ok() else settings.EXIT_NOT_ACCEPTED
            return VadTrainingCli.c_TrainFlow(args)
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return settings.EXIT_FAILED
        finally:
            pass

    @staticmethod
    def c_Score(model: Path, test_set: VadDataset) -> ServiceResult[dict[str, float]]:
        """Benchmark model against the other detectors on test_set."""
        try:
            loaded = BenchmarkRunnerLoader.s_Load(model)
            runners = loaded.m_get_data()
            if loaded.m_is_err() or runners is None:
                return loaded.m_as_error()
            return VadBenchmark(runners).m_run(test_set)
        except Exception as exc:
            return ServiceResult.s_Err(f"Benchmark failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_TrainFlow(args: argparse.Namespace) -> int:
        """Run train or smoke; a smoke run without --out-dir leaves nothing behind."""
        settings = VadTrainingConstants
        try:
            if args.out_dir:
                return VadTrainingCli.c_TrainInto(args, Path(args.out_dir))
            with tempfile.TemporaryDirectory(
                prefix=settings.SMOKE_DIR_PREFIX, ignore_cleanup_errors=True
            ) as temporary:
                return VadTrainingCli.c_TrainInto(args, Path(temporary))
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return settings.EXIT_FAILED
        finally:
            pass

    @staticmethod
    def c_TrainInto(args: argparse.Namespace, work: Path) -> int:
        """train (real manifest, Silero teacher) or smoke (synthetic corpus, energy teacher)."""
        settings = VadTrainingConstants
        try:
            smoke = args.command == "smoke"
            manifest = DatasetManifest()
            if smoke:
                manifest = SyntheticVadCorpus().m_write(work / "corpus")
            else:
                loaded = manifest.m_load(Path(args.manifest))
                if loaded.m_is_err():
                    print(loaded.m_get_message())
                    return settings.EXIT_FAILED
            entries = manifest.m_iter_shippable()
            labeler = TeacherLabeler(SyntheticEnergyRunner() if smoke else None)
            host = OptionalModuleHost()
            model = ResonantVadCnn(host)
            if model.m_build().m_is_err():
                print("torch is not installed: use the training venv (requirements-training.txt)")
                return settings.EXIT_FAILED
            items = settings.SMOKE_ITEMS_PER_ENTRY if smoke else settings.ITEMS_PER_ENTRY
            batch = settings.SMOKE_BATCH_SIZE if smoke else settings.DEFAULT_BATCH_SIZE
            trainer = VadTrainer(
                host,
                model,
                VadDataset(entries, DatasetSplit.TRAIN, labeler, items_per_entry=items),
                VadDataset(entries, DatasetSplit.VALIDATION, labeler),
                work,
                device=args.device,
                batch_size=batch,
            )
            trained = trainer.m_train(args.epochs)
            print(trained.m_get_message(), trained.m_get_data())
            if trained.m_is_err() or not smoke:
                return settings.EXIT_OK if trained.m_is_ok() else settings.EXIT_FAILED
            onnx_path = work / ResonantCnnConstants.MODEL_FILE_NAME
            exported = OnnxExporter(host).m_export(Path(str(trained.m_get_data())), onnx_path)
            print(exported.m_get_message())
            test = VadDataset(entries, DatasetSplit.TEST, labeler)
            bench = VadTrainingCli.c_Score(onnx_path, test)
            if bench.m_is_err():
                print(bench.m_get_message())
            else:
                print(json.dumps(bench.m_get_data(), indent=2))
            passed = exported.m_is_ok() and bench.m_is_ok()
            return settings.EXIT_OK if passed else settings.EXIT_FAILED
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return settings.EXIT_FAILED
        finally:
            pass
