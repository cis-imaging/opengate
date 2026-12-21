#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Review item B1: PositroniumSource must honour the standard GenericSource
options 'position.confine' and 'weight'.
"""

import opengate as gate
from opengate.tests import utility

import numpy as np
import uproot

# Units
MeV = gate.g4_units.MeV
mm = gate.g4_units.mm
m = gate.g4_units.m
cm = gate.g4_units.cm
ns = gate.g4_units.ns

TARGET_CENTER = np.array([10.0 * cm, 0.0, 0.0])
TARGET_HALF_SIZE = 2.0 * cm
SOURCE_WEIGHT = 2.0

if __name__ == "__main__":
    paths = utility.get_default_test_paths(
        __file__, "gate_test140_positronium_confine_weight", output_folder="test140"
    )
    print("Starting")

    # create the simulation
    sim = gate.Simulation()

    # main options
    sim.g4_verbose = False
    sim.g4_verbose_level = 1
    sim.number_of_threads = 1
    sim.output_dir = paths.output
    sim.random_seed = 1234

    world = sim.world
    world.size = [1 * m, 1 * m, 1 * m]

    # volume to confine the source in
    target = sim.add_volume("Box", "target")
    target.size = [2 * TARGET_HALF_SIZE] * 3
    target.translation = list(TARGET_CENTER)
    target.material = "G4_AIR"

    # test source: a large sphere confined to the small box
    source = sim.add_source("PositroniumSource", "source")
    source.number_of_primaries = 1000
    source.position.type = "sphere"
    source.position.radius = 20 * cm
    source.position.confine = "target"
    source.weight = SOURCE_WEIGHT

    source.channels_from_fractions.fractions = [1.0]
    source.channels_from_fractions.decay_kinds = ["k2Gamma"]
    source.positronium_lifetimes = [0.122 * ns]
    source.prompt_photon_probabilities = [0.0]
    source.prompt_photon_energies = [1.244 * MeV]

    # actors
    stats = sim.add_actor("SimulationStatisticsActor", "Stats")

    phsp = sim.add_actor("PhaseSpaceActor", "PhaseSpace")
    phsp.attributes = ["EventPosition", "Weight"]
    phsp.steps_to_store = "first"
    F = gate.actors.filters.GateFilterBuilder()
    phsp.filter = F.ParticleName == "gamma"
    phsp.output_filename = "output_positronium_confine_weight.root"

    # start simulation
    sim.run()
    print(stats)

    df = uproot.open(phsp.get_output_path())["PhaseSpace"].arrays(library="pd")

    # check confine: every annihilation vertex must lie inside the target box
    positions = np.column_stack(
        [df["EventPosition_X"], df["EventPosition_Y"], df["EventPosition_Z"]]
    )
    inside = np.all(np.abs(positions - TARGET_CENTER) <= TARGET_HALF_SIZE, axis=1)
    is_ok_confine = utility.print_test(
        bool(np.all(inside)),
        f"Confine: {np.count_nonzero(inside)} / {len(inside)} vertices inside the target",
    )

    # check weight: every primary must carry the source weight
    is_ok_weight = utility.print_test(
        bool(np.allclose(df["Weight"], SOURCE_WEIGHT)),
        f"Weight: expected {SOURCE_WEIGHT}, found values {np.unique(df['Weight'])}",
    )

    utility.test_ok(is_ok_confine and is_ok_weight)
