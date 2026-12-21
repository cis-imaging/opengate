#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Review item I3: parameter values outside their physical range must be
rejected with a fatal error before the run.

Each case runs in a child process: only one simulation can run per process,
and on unfixed code some invalid cases could crash or hang instead of raising.
"""

import subprocess
import sys

import opengate as gate
from opengate.tests import utility

# Units
MeV = gate.g4_units.MeV
mm = gate.g4_units.mm
m = gate.g4_units.m
cm = gate.g4_units.cm
ns = gate.g4_units.ns

# A valid single-channel configuration (fractions input); each case overrides
# some parameters. 'channels_from_intensities' replaces the fractions input.
BASE = {
    "fractions": [1.0],
    "decay_kinds": ["k2Gamma"],
    "positronium_lifetimes": [0.122 * ns],
    "prompt_photon_probabilities": [0.5],
    "prompt_photon_energies": [1.244 * MeV],
    "mean_positron_range": [0.0 * mm],
    "electron_capture_probabilities": [0.0],
}

CASES = {
    # name: (overrides, expected_fatal)
    "valid_configuration": ({}, False),
    "prompt_probability_above_1": ({"prompt_photon_probabilities": [5.0]}, True),
    "prompt_probability_negative": ({"prompt_photon_probabilities": [-0.1]}, True),
    "prompt_energy_not_positive": ({"prompt_photon_energies": [0.0]}, True),
    # prompt probability 1 so that the unfixed code cannot loop forever (B5)
    "electron_capture_above_1": (
        {"electron_capture_probabilities": [1.5], "prompt_photon_probabilities": [1.0]},
        True,
    ),
    "electron_capture_negative": ({"electron_capture_probabilities": [-0.5]}, True),
    "lifetime_negative": ({"positronium_lifetimes": [-1.0 * ns]}, True),
    "mean_positron_range_negative": ({"mean_positron_range": [-1.0 * mm]}, True),
    "fraction_negative": (
        {
            "fractions": [-0.5, 1.5],
            "decay_kinds": ["k2Gamma", "k3Gamma"],
            "positronium_lifetimes": [0.122 * ns] * 2,
            "prompt_photon_probabilities": [0.5] * 2,
            "prompt_photon_energies": [1.244 * MeV] * 2,
            "mean_positron_range": [0.0] * 2,
            "electron_capture_probabilities": [0.0] * 2,
        },
        True,
    ),
    # an ortho-Ps lifetime longer than in vacuum (142 ns) gives a negative
    # pick-off (2γ) fraction
    "ortho_ps_lifetime_above_vacuum": (
        {
            "channels_from_intensities": {
                "intensities": [1.0, 1.0],
                "positron_interactions": ["kOrthoPs", "kParaPs"],
            },
            "positronium_lifetimes": [200.0 * ns, 0.125 * ns],
            "prompt_photon_probabilities": [0.5] * 2,
            "prompt_photon_energies": [1.244 * MeV] * 2,
            "mean_positron_range": [0.0] * 2,
            "electron_capture_probabilities": [0.0] * 2,
        },
        True,
    ),
}

CHILD_TIMEOUT_S = 120


def run_case(case_name):
    overrides, _ = CASES[case_name]
    p = {**BASE, **overrides}

    sim = gate.Simulation()
    sim.g4_verbose = False
    sim.number_of_threads = 1
    sim.random_seed = 1234
    sim.world.size = [1 * m, 1 * m, 1 * m]

    source = sim.add_source("PositroniumSource", "source")
    source.number_of_primaries = 100
    source.position.type = "sphere"
    source.position.radius = 1 * cm

    if "channels_from_intensities" in p:
        intensities = p["channels_from_intensities"]
        source.channels_from_intensities.intensities = intensities["intensities"]
        source.channels_from_intensities.positron_interactions = intensities[
            "positron_interactions"
        ]
    else:
        source.channels_from_fractions.fractions = p["fractions"]
        source.channels_from_fractions.decay_kinds = p["decay_kinds"]
    source.positronium_lifetimes = p["positronium_lifetimes"]
    source.prompt_photon_probabilities = p["prompt_photon_probabilities"]
    source.prompt_photon_energies = p["prompt_photon_energies"]
    source.mean_positron_range = p["mean_positron_range"]
    source.electron_capture_probabilities = p["electron_capture_probabilities"]

    sim.run()


def check_case(case_name):
    _, expected_fatal = CASES[case_name]
    try:
        result = subprocess.run(
            [sys.executable, __file__, case_name],
            capture_output=True,
            text=True,
            timeout=CHILD_TIMEOUT_S,
        )
    except subprocess.TimeoutExpired:
        return utility.print_test(False, f"Case '{case_name}': timed out")

    rc = result.returncode
    if rc < 0:
        outcome = f"crashed (signal {-rc})"
        b = False
    elif rc == 0:
        outcome = "accepted"
        b = not expected_fatal
    else:
        outcome = "rejected with an error"
        b = expected_fatal
    expected = "rejected" if expected_fatal else "accepted"
    msg = f"Case '{case_name}': {outcome}, expected {expected}"
    if not b:
        msg += "\n" + "\n".join(result.stderr.strip().splitlines()[-3:])
    return utility.print_test(b, msg)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_case(sys.argv[1])
        sys.exit(0)

    paths = utility.get_default_test_paths(
        __file__, "gate_test140_positronium_parameter_ranges", output_folder="test140"
    )
    print("Starting")

    is_ok = True
    for name in CASES:
        is_ok = check_case(name) and is_ok

    utility.test_ok(is_ok)
