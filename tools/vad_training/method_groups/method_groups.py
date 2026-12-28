"""Sorts the numbers of every training method by what they are about."""


class MethodGroups:
    """Two pages for every method, each with groups that have a title."""

    TRAINING: str = "Training and breeding"
    BUILDING: str = "Neurons and connections"
    PAGES: tuple[str, ...] = (TRAINING, BUILDING)
    OTHER: str = "More"  # what no group names; nothing may get lost
    START: str = "random_start"  # of StudioSettings, but only NEAT uses it
    LIKES: tuple[str, ...] = ("liked_share", "liked_keep")
    GROW: tuple[str, ...] = (
        "grow_after", "grow_share", "grow_neurons", "grow_waves", "grow_parents", "grow_children",
        "grow_strength",
    )
    # what titles begin with that the title of the group says already
    SAID: tuple[str, ...] = ("Grow: ", "Grow after ", "Stuck: ", "Stuck after ", "Simpler: ",
                             "Growing: ", "Setback: ")
    GROUPS: dict[str, dict[str, tuple[tuple[str, tuple[str, ...]], ...]]] = {
        "neat": {
            TRAINING: (
                ("Networks and sound scenes", ("population", "batches", "keep", "scenes")),
                ("Start of a round", (START, "random_share", "seed_step")),
                ("Quality at cost, for the first generations", (
                    "qac_last", "qac_quality", "qac_cost", "qac_quality_end", "qac_cost_end")),
                ("Parents", ("advantage", "elites", *LIKES)),
                ("Traits of a round, also for HYBRID", (
                    "trait_jobs", "trait_chance", "trait_most", "trait_links",
                    "trait_neurons", "trait_sure", "trait_give_up", "trait_start")),
                ("Changes of the weights", ("weight_rate", "weight_step", "strongest")),
            ),
            BUILDING: (
                ("New neurons", ("add_neuron", "new_at_once", "new_links")),
                ("New connections", ("add_link", "gate_links", "high_formant")),
                ("Losing neurons and connections", ("remove_neuron", "remove_link")),
                ("Large new networks while the points stand still", GROW),
            ),
        },
        "hybrid": {
            TRAINING: (
                ("Networks and sound scenes", ("population", "scenes", "excerpt")),
                ("Training time and memory", (
                    "train_seconds", "final_share", "group", "step_memory")),
                ("Parents", ("advantage", "elites", "crossover", *LIKES)),
                ("Changes of the weights", ("seed_step", "strongest")),
                ("How it learns", ("learning_rate", "imitation", "variation", "trait_jobs")),
            ),
            BUILDING: (
                ("New neurons", ("add_neuron", "new_at_once", "new_links")),
                ("New connections", ("gate_links",)),
                ("Layers", ("change_layers", "layer_neurons", "layers_min", "layers_max")),
                ("Getting simpler", (
                    "lose_neuron", "lose_link", "cut_most", "remove_neuron", "prune_loss")),
                ("When no better network comes", (
                    "stall_after", "stall_add_neuron", "stall_remove_neuron", "rise_add",
                    "rise_remove", "rise_most")),
                ("Large new networks while the points stand still", GROW),
            ),
        },
        "gru": {
            TRAINING: (
                ("Training time and sound scenes", (
                    "generations", "steps", "scenes", "check_every", "patience")),
                ("How it learns", ("learning_rate", "dropout", "variation", "trait_jobs")),
                ("Start of a round", ("seeds", "seed_step")),
                ("Going back after a setback", ("setback", "setback_checks")),
            ),
            BUILDING: (
                ("Size", ("units", "layers", "units_2", "units_3")),
                ("New units while the error stands still", (
                    "grow_after", "grow_gain", "grow_units", "grow_waves", "grow_most",
                    "grow_shake")),
            ),
        },
    }

    @staticmethod
    def s_Sort(kind: str, page: str, names: list[str]) -> list[tuple[str, list[str]]]:
        """Return the groups of a page with those of the names that belong there; none is empty."""
        try:
            pages = MethodGroups.GROUPS[kind]
            found = [(title, [name for name in members if name in names])
                     for title, members in pages[page]]
            if page == MethodGroups.TRAINING:
                known = {name for groups in pages.values() for _, members in groups
                         for name in members}
                found.append((MethodGroups.OTHER, [name for name in names if name not in known]))
            return [(title, members) for title, members in found if members]
        except KeyError as exc:
            raise ValueError(f"there is no page {exc} of the numbers of {kind}") from exc
        finally:
            pass

    @staticmethod
    def s_Short(title: str) -> str:
        """Return the title of a number without what its group says already."""
        try:
            for words in MethodGroups.SAID:
                if title.startswith(words):
                    rest = title.removeprefix(words)
                    rest = f"after {rest}" if words.endswith("after ") else rest
                    return rest[:1].upper() + rest[1:]
            return title
        except Exception:
            raise
        finally:
            pass
