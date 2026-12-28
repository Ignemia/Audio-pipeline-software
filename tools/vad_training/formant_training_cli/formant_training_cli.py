"""Command line of the formant network training: prepare, seal, evolve, gradient."""

import argparse
from pathlib import Path

from tools.app_log import AppLog
from tools.vad_training.answer_experiment import AnswerExperiment
from tools.vad_training.champion_translator import ChampionTranslator
from tools.vad_training.enums import FormantModelKind
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.formant_scene_mixer import FormantSceneMixer
from tools.vad_training.formant_training_cli.utils import (
    Formant_Collect_Entries,
    Formant_Collect_Responses,
    Formant_Load_Words,
    Formant_Seal,
    Formant_Speaker_Bands,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gru_generation_trainer import GruGenerationTrainer
from tools.vad_training.hybrid_trainer import HybridTrainer
from tools.vad_training.pretrain_job import PretrainJob
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_settings import TrainingSettings


class FormantTrainingCli:
    """py tools/vad_training/formant_training_cli/__init__.py <command>."""

    BUSY: str = "The specialists are training. Stop them first: both together are too much."

    @staticmethod
    def c_Queue(args: argparse.Namespace) -> int:
        """Train the normal rounds, never beside the specialists."""
        try:
            store = EvolutionRunStore(Path(args.run or K.DEFAULT_RUN_DIR))
            queue = TrainingRunQueue(store, Path(args.data))
            if queue.m_is_active(TrainingRunQueue.SPECIALISTS):
                print(FormantTrainingCli.BUSY)
                return 1
            if not queue.m_is_active():  # what stopped the last training must not stop this one
                EvolutionRunFolder.s_Delete(store.m_root / TrainingRunQueue.STOP_FILE)
            return queue.m_run(TrainingRunQueue.s_Slots(args.slots), args.until)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Parser() -> argparse.ArgumentParser:
        """Build the argument parser."""
        try:
            parser = argparse.ArgumentParser(prog="formant_training")
            parser.add_argument(
                "command",
                choices=(
                    "prepare", "seal", "evolve", "gradient", "translate", "queue",
                    "pretrain", "specialists", "step", AnswerExperiment.COMMAND,
                ),
            )
            parser.add_argument("--data", default=K.DATA_DIR)
            parser.add_argument("--run", default="")
            parser.add_argument("--train-scenes", type=int, default=K.TRAIN_SCENES)
            parser.add_argument("--dev-scenes", type=int, default=K.DEV_SCENES)
            parser.add_argument("--workers", type=int, default=8)
            parser.add_argument("--seed", type=int, default=0)
            parser.add_argument("--generations", type=int, default=0)
            parser.add_argument("--minutes", type=float, default=K.MINUTES_PER_SEED)
            parser.add_argument("--population", type=int, default=K.POPULATION)
            parser.add_argument("--checkpoint", default="")
            parser.add_argument("--kind", choices=("gru", "hybrid"), default="gru")
            parser.add_argument("--genome", default="")
            parser.add_argument("--family", nargs="*", default=[], help="runs that train with it")
            parser.add_argument("--runners", type=int, default=1)
            parser.add_argument("--device", choices=("", "cpu"), default="")
            parser.add_argument("--steps", type=int, default=0)
            parser.add_argument("--slots", default="neat=2,gru=2,hybrid=2")
            parser.add_argument(
                "--until", default="",
                help="stop at a time (10:45) or after so much training (--until=-1:30)"
            )
            return parser
        except Exception as exc:
            raise RuntimeError("Failed to build the parser") from exc
        finally:
            pass

    @staticmethod
    def c_Prepare(args: argparse.Namespace) -> int:
        """Mix the train and dev scenes and cache their features."""
        try:
            data_dir = Path(args.data).resolve()
            entries = Formant_Collect_Entries(data_dir)
            responses = Formant_Collect_Responses(data_dir)
            words = Formant_Load_Words(data_dir)
            bands = Formant_Speaker_Bands(entries, words)
            print(
                f"clips {len(entries)}, room responses {len(responses)}, speakers with "
                f"formant labels {len(bands)}"
            )
            store = FormantFeatureStore(data_dir / "features", args.workers)
            for split, count in (("train", args.train_scenes), ("dev", args.dev_scenes)):
                mixer = FormantSceneMixer(entries, split, words, bands, responses)
                built = store.m_build(split, count, mixer)
                if built.m_is_err():
                    print(built.m_get_message())
                    return 1
                print(f"{split}: {built.m_get_message()} -> {built.m_get_data()}")
            return 0
        except Exception as exc:
            AppLog.s_Failed(exc, "prepare failed")
            return 1
        finally:
            pass

    @staticmethod
    def c_Gradient(args: argparse.Namespace) -> int:
        """Train a GRU, or evolve and train networks (HYBRID), for one seed."""
        try:
            store = FormantFeatureStore(Path(args.data).resolve() / "features")
            run = args.run or f"{K.DEFAULT_RUN_DIR}/{args.kind}_seed{args.seed}"
            if args.kind == "hybrid":
                result = HybridTrainer(store, Path(run).resolve()).m_evolve(args.seed, args.genome)
            elif (Path(run) / TrainingSettings.FILE).is_file():  # planned by the window
                folders = [Path(folder).resolve() for folder in (run, *args.family)]
                result = GruGenerationTrainer(
                    store, folders, args.runners, args.device, args.minutes
                ).m_train()
            else:
                trainer = FormantGradientTrainer(
                    store, Path(run).resolve(), minutes=args.minutes, steps=args.steps
                )
                result = trainer.m_train(FormantModelKind.GRU, args.seed)
            print(result.m_get_message())
            return 1 if result.m_is_err() else 0
        except Exception as exc:
            AppLog.s_Failed(exc, "gradient training failed")
            return 1
        finally:
            pass

    @staticmethod
    def c_Evolve(args: argparse.Namespace) -> int:
        """Run NEAT for one seed."""
        try:
            store = FormantFeatureStore(Path(args.data).resolve() / "features")
            trainer = FormantNeatTrainer(
                store,
                Path(args.run or f"{K.DEFAULT_RUN_DIR}/neat_seed{args.seed}").resolve(),
                population=args.population,
                generations=args.generations,
                minutes=args.minutes,
                checkpoint=args.checkpoint,
            )
            result = trainer.m_evolve(args.seed)
            print(result.m_get_message())
            if result.m_is_err():
                return 1
            print(f"best model: {result.m_get_data()}")
            return 0
        except Exception as exc:
            AppLog.s_Failed(exc, "evolve failed")
            return 1
        finally:
            pass

    @staticmethod
    def c_Log(args: argparse.Namespace) -> tuple[Path, str]:
        """Return where the process of a command keeps its log, and under which name."""
        try:
            run = Path(args.run or K.DEFAULT_RUN_DIR)
            if args.command == SpecialistRound.COMMAND:
                home = StepFolder(run.resolve())
                return home.m_root, home.m_column
            if args.command == SpecialistRound.FOLDER:
                return run / SpecialistRound.FOLDER, "round"
            return run, args.command
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Main(argv: list[str] | None = None) -> int:
        """Run one command; exit code 0 on success."""
        try:
            args = FormantTrainingCli.c_Parser().parse_args(argv)
            AppLog.s_Begin(*FormantTrainingCli.c_Log(args))
            if args.command == "prepare":
                return FormantTrainingCli.c_Prepare(args)
            if args.command == "seal":
                print(f"sealed files: {Formant_Seal(Path(args.data).resolve())}")
                return 0
            if args.command == "queue":
                return FormantTrainingCli.c_Queue(args)
            if args.command == "translate":
                store = FormantFeatureStore(Path(args.data).resolve() / "features")
                translator = ChampionTranslator(store)
                done = translator.m_translate(args.genome, Path(args.run), args.minutes)
                print(done.m_get_message())
                return 1 if done.m_is_err() else 0
            if args.command == "pretrain":  # <runs>/designs/pretraining/<number>
                folder = Path(args.run).resolve()
                return PretrainJob(folder.parents[2], Path(args.data)).m_work(folder)
            if args.command == SpecialistRound.COMMAND:
                return SpecialistRound.s_Work(Path(args.run), Path(args.data).resolve())
            if args.command == AnswerExperiment.COMMAND:
                return AnswerExperiment(Path(args.run), Path(args.data)).m_run()
            if args.command == "specialists":
                runs = EvolutionRunStore(Path(args.run or K.DEFAULT_RUN_DIR))
                return SpecialistRound(runs, Path(args.data)).m_run(args.runners)
            if args.command == "gradient":
                return FormantTrainingCli.c_Gradient(args)
            return FormantTrainingCli.c_Evolve(args)
        except SystemExit:
            raise
        except Exception as exc:
            AppLog.s_Failed(exc, "error")
            return 1
        finally:
            AppLog.s_End()
