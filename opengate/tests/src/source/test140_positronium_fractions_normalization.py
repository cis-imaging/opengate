#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Review item B4: fractions that do not sum to 1 must be normalized
(as stated in the documentation). With fractions [1, 1] and decay kinds
[k2Gamma, k3Gamma], half of the events must produce 3 photons.
"""

import opengate as gate
from opengate.tests import utility
import math

# Units
MeV = gate.g4_units.MeV
m = gate.g4_units.m
cm = gate.g4_units.cm
ns = gate.g4_units.ns

if __name__ == "__main__":
    paths = utility.get_default_test_paths(
        __file__,
        "gate_test140_positronium_fractions_normalization",
        output_folder="test140",
    )
    print("Starting")

    # create the simulation
    sim = gate.Simulation()
    sim.physics_manager.physics_list_name = "G4EmLivermorePolarizedPhysics"

    # main options
    sim.g4_verbose = False
    sim.g4_verbose_level = 1
    sim.number_of_threads = 1
    sim.output_dir = paths.output
    sim.random_seed = 1234

    world = sim.world
    world.size = [2 * m, 2 * m, 2 * m]

    # parameters
    n = 2000

    # test source: fractions intentionally not normalized
    source = sim.add_source("PositroniumSource", "source")
    source.number_of_primaries = n
    source.position.type = "sphere"
    source.position.radius = 1 * cm

    source.channels_from_fractions.fractions = [1.0, 1.0]
    source.channels_from_fractions.decay_kinds = ["k2Gamma", "k3Gamma"]
    source.positronium_lifetimes = [0.122 * ns, 0.122 * ns]
    source.prompt_photon_probabilities = [0.0, 0.0]
    source.prompt_photon_energies = [1.244 * MeV, 1.244 * MeV]

    # actors
    stats = sim.add_actor("SimulationStatisticsActor", "Stats")
    stats.track_types_flag = True

    # start simulation
    sim.run()
    print(stats)

    # expected: n/2 events with 2 photons and n/2 events with 3 photons.
    # Standard deviation of the total is sqrt(n * 0.25) ~ 22 photons.
    # Without normalization, every event gets 2 photons (2 * n).
    expected_number_of_photons = n * 0.5 * 2 + n * 0.5 * 3
    number_of_photons = stats.user_output.stats.merged_data.track_types.gamma
    is_ok = utility.print_test(
        math.isclose(
            number_of_photons, expected_number_of_photons, rel_tol=0.0, abs_tol=150.0
        ),
        f"Number of photons: {number_of_photons} (expected {expected_number_of_photons})",
    )
    utility.test_ok(is_ok)
