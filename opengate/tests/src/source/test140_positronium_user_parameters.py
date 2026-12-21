#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Review item B7: running a simulation must not overwrite the parameters set by
the user on the PositroniumSource (the intensities input is expanded into
2γ/3γ channels internally, but the user's lists must stay as they were).
"""

import copy

import opengate as gate
from opengate.tests import utility

# Units
MeV = gate.g4_units.MeV
m = gate.g4_units.m
cm = gate.g4_units.cm
ns = gate.g4_units.ns

USER_PARAMETERS = [
    "channels_from_fractions",
    "channels_from_intensities",
    "positronium_lifetimes",
    "prompt_photon_probabilities",
    "prompt_photon_energies",
    "mean_positron_range",
    "electron_capture_probabilities",
]


def as_plain(value):
    # Box -> dict so that the comparison and the printout are simple
    return value.to_dict() if hasattr(value, "to_dict") else value


if __name__ == "__main__":
    paths = utility.get_default_test_paths(
        __file__, "gate_test140_positronium_user_parameters", output_folder="test140"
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

    # test source, defined from intensities
    source = sim.add_source("PositroniumSource", "source")
    source.number_of_primaries = 100
    source.position.type = "sphere"
    source.position.radius = 1 * cm

    source.channels_from_intensities.intensities = [12, 4, 2, 2]
    source.channels_from_intensities.positron_interactions = [
        "kDirect",
        "kOrthoPs",
        "kParaPs",
        "kOrthoPs",
    ]
    source.positronium_lifetimes = [0.4 * ns, 2.0 * ns, 0.125 * ns, 50.0 * ns]
    source.prompt_photon_probabilities = [0.5, 0.6, 0.7, 0.8]
    source.prompt_photon_energies = [1.0 * MeV, 2.0 * MeV, 3.0 * MeV, 4.0 * MeV]
    source.mean_positron_range = [0.0, 0.0, 0.0, 0.0]
    source.electron_capture_probabilities = [0.0, 0.0, 0.0, 0.0]

    before = {p: copy.deepcopy(as_plain(getattr(source, p))) for p in USER_PARAMETERS}

    # start simulation
    sim.run()

    is_ok = True
    for p in USER_PARAMETERS:
        after = as_plain(getattr(source, p))
        b = after == before[p]
        msg = f"Parameter '{p}' unchanged by the run"
        if not b:
            msg += f"\n    before: {before[p]}\n    after:  {after}"
        is_ok = utility.print_test(b, msg) and is_ok

    utility.test_ok(is_ok)
