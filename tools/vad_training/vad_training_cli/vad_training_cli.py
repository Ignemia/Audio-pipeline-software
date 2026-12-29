"""Command line of the ResonantVAD-CNN toolchain: attribution, train, export, benchmark, smoke."""

import argparse
import json
import tempfile
from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import ResonantCnnConstants, ResonantCnnRunner
from tools.vad_training.benchmark_runner_loader import BenchmarkRunnerLoader
from tools.vad_training.dataset_manifest import DatasetManifest
from tools.vad_training.enums import DatasetSplit, TrainingCommand
from tools.vad_training.manifest_entry import ManifestEntry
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
            args = VadTrainingCli.c_Parser().parse_args(argv)
            return VadTrainingCli.c_Dispatch(args)
        except SystemExit as exc:
            return exc.code if isinstance(exc.code, int) else settings.EXIT_USAGE
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return settings.EXIT_FAILED
        finally:
            pass

    @staticmethod
    def c_Parser() -> argparse.ArgumentParser:
        """Describe every command and its options."""
        settings = VadTrainingConstants
        try:
            parser = argparse.ArgumentParser(prog="vad_training", description=__doc__)
            sub = parser.add_subparsers(dest="command", required=True)
            att = sub.add_parser(
                TrainingCommand.ATTRIBUTION.value, help="write ATTRIBUTION.md of shippable clips"
            )
            att.add_argument("--manifest", required=True)
            att.add_argument("--out", default="ATTRIBUTION.md")
            train = sub.add_parser(TrainingCommand.TRAIN.value)
            train.add_argument("--manifest", required=True)
            train.add_argument("--epochs", type=int, default=settings.DEFAULT_EPOCHS)
            train.add_argument("--out-dir", default=settings.CHECKPOINT_DIR)
            smoke = sub.add_parser(TrainingCommand.SMOKE.value)
            smoke.add_argument("--epochs", type=int, default=settings.SMOKE_EPOCHS)
            smoke.add_argument("--out-dir", default=None)  # None: a temporary folder
            for runs_the_model in (train, smoke):
                runs_the_model.add_argument("--device", default="cpu")
            exp = sub.add_parser(TrainingCommand.EXPORT.value)
            exp.add_argument("--ckpt", required=True)
            exp.add_argument("--out", default=ResonantCnnRunner.s_DefaultModelPath())
            bench = sub.add_parser(TrainingCommand.BENCHMARK.value)
            bench.add_argument("--model", required=True)
            bench.add_argument("--manifest", required=True)
            return parser
        except Exception as exc:
            raise RuntimeError(f"Building the command line failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_Dispatch(args: argparse.Namespace) -> int:
        """Run the handler of the command; a command without one fails."""
        settings = VadTrainingConstants
        try:
            handlers = {
                TrainingCommand.ATTRIBUTION: VadTrainingCli.c_Attribution,
                TrainingCommand.TRAIN: VadTrainingCli.c_Train,
                TrainingCommand.SMOKE: VadTrainingCli.c_Smoke,
                TrainingCommand.EXPORT: VadTrainingCli.c_Export,
                TrainingCommand.BENCHMARK: VadTrainingCli.c_Benchmark,
            }
            return handlers[TrainingCommand(args.command)](args)
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return settings.EXIT_FAILED
        finally:
            pass

    @staticmethod
    def c_LoadManifest(path: str) -> ServiceResult[DatasetManifest]:
        """Read the manifest at path; the error says why it cannot be read."""
        try:
            manifest = DatasetManifest()
            loaded = manifest.m_load(Path(path))
            if loaded.m_is_err():
                return loaded.m_as_error()
            return ServiceResult.s_Ok(manifest, loaded.m_get_message())
        except Exception as exc:
            return ServiceResult.s_Err(f"Manifest load failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_Attribution(args: argparse.Namespace) -> int:
        """attribution: write the credits of the shippable clips."""
        settings = VadTrainingConstants
        try:
            loaded = VadTrainingCli.c_LoadManifest(args.manifest)
            manifest = loaded.m_get_data()
            if loaded.m_is_err() or manifest is None:
                print(loaded.m_get_message())
                return settings.EXIT_FAILED
            written = manifest.m_write_attribution(Path(args.out))
            return settings.EXIT_OK if written else settings.EXIT_FAILED
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return settings.EXIT_FAILED
        finally:
            pass

    @staticmethod
    def c_Export(args: argparse.Namespace) -> int:
        """export: turn a checkpoint into the ONNX model of the app."""
        settings = VadTrainingConstants
        try:
            res = OnnxExporter(OptionalModuleHost()).m_export(Path(args.ckpt), Path(args.out))
            print(res.m_get_message())
            return settings.EXIT_OK if res.m_is_ok() else settings.EXIT_FAILED
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return settings.EXIT_FAILED
        finally:
            pass

    @staticmethod
    def c_Benchmark(args: argparse.Namespace) -> int:
        """benchmark: score a model on the test split and apply the acceptance gate."""
        settings = VadTrainingConstants
        try:
            loaded = VadTrainingCli.c_LoadManifest(args.manifest)
            manifest = loaded.m_get_data()
            if loaded.m_is_err() or manifest is None:
                print(loaded.m_get_message())
                return settings.EXIT_FAILED
            test = VadDataset(manifest.m_iter_all(), DatasetSplit.TEST, TeacherLabeler())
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
    def c_Fit(
        args: argparse.Namespace,
        host: OptionalModuleHost,
        entries: list[ManifestEntry],
        labeler: TeacherLabeler,
        work: Path,
        items_per_entry: int,
        batch_size: int,
    ) -> ServiceResult[str]:
        """Build the model, train it on the entries and return the best checkpoint's path."""
        try:
            model = ResonantVadCnn(host)
            if model.m_build().m_is_err():
                missing = (
                    "torch is not installed: use the training venv (requirements-training.txt)"
                )
                print(missing)
                return ServiceResult.s_Err(missing, StatusCode.ERROR)
            trainer = VadTrainer(
                host,
                model,
                VadDataset(entries, DatasetSplit.TRAIN, labeler, items_per_entry=items_per_entry),
                VadDataset(entries, DatasetSplit.VALIDATION, labeler),
                work,
                device=args.device,
                batch_size=batch_size,
            )
            trained = trainer.m_train(args.epochs)
            print(trained.m_get_message(), trained.m_get_data())
            return trained
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return ServiceResult.s_Err(f"Training failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_Train(args: argparse.Namespace) -> int:
        """train: fit on the shippable clips of a manifest, with Silero as the teacher."""
        settings = VadTrainingConstants
        try:
            loaded = VadTrainingCli.c_LoadManifest(args.manifest)
            manifest = loaded.m_get_data()
            if loaded.m_is_err() or manifest is None:
                print(loaded.m_get_message())
                return settings.EXIT_FAILED
            trained = VadTrainingCli.c_Fit(
                args,
                OptionalModuleHost(),
                manifest.m_iter_shippable(),
                TeacherLabeler(),
                Path(args.out_dir or settings.CHECKPOINT_DIR),
                settings.ITEMS_PER_ENTRY,
                settings.DEFAULT_BATCH_SIZE,
            )
            return settings.EXIT_OK if trained.m_is_ok() else settings.EXIT_FAILED
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return settings.EXIT_FAILED
        finally:
            pass

    @staticmethod
    def c_Smoke(args: argparse.Namespace) -> int:
        """smoke: run the whole chain on a synthetic corpus.

        Without --out-dir it leaves nothing behind.
        """
        settings = VadTrainingConstants
        try:
            if args.out_dir:
                return VadTrainingCli.c_SmokeInto(args, Path(args.out_dir))
            with tempfile.TemporaryDirectory(
                prefix=settings.SMOKE_DIR_PREFIX, ignore_cleanup_errors=True
            ) as temporary:
                return VadTrainingCli.c_SmokeInto(args, Path(temporary))
        except Exception as exc:
            print(f"vad_training failed: {exc}")
            return settings.EXIT_FAILED
        finally:
            pass

    @staticmethod
    def c_SmokeInto(args: argparse.Namespace, work: Path) -> int:
        """Train on the synthetic corpus (energy teacher), export and benchmark in work."""
        settings = VadTrainingConstants
        try:
            entries = SyntheticVadCorpus().m_write(work / "corpus").m_iter_shippable()
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            host = OptionalModuleHost()
            trained = VadTrainingCli.c_Fit(
                args,
                host,
                entries,
                labeler,
                work,
                settings.SMOKE_ITEMS_PER_ENTRY,
                settings.SMOKE_BATCH_SIZE,
            )
            if trained.m_is_err():
                return settings.EXIT_FAILED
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
