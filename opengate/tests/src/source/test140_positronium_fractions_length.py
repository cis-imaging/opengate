#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Review item B3: the length of 'fractions' must be checked against the other
per-channel parameters. A mismatch must be rejected with a fatal error before
the run (otherwise the C++ model reads past the end of its vectors).

Note: when 'mean_positron_range' and 'electron_capture_probabilities' are left
at their defaults, they are created with len(fractions) entries and the
existing length check catches the mismatch by accident. The bug shows only
when the user sets both optional parameters explicitly.

Each case runs in a child process: only one simulation can run per process,
and on unfixed code the invalid case may crash instead of raising.
"""

import subprocess
import sys

import opengate as gate
from opengate.tests import utility

# Units
MeV = gate.g4_units.MeV
m = gate.g4_units.m
cm = gate.g4_units.cm
ns = gate.g4_units.ns

CASES = {
    # name: (fractions, set_optional_parameters, expected_fatal)
    "valid_lengths": ([0.5, 0.5], True, False),
    "too_many_fractions_default_optional": ([0.2, 0.3, 0.5], False, True),
    "too_few_fractions_default_optional": ([1.0], False, True),
    "too_many_fractions_explicit_optional": ([0.2, 0.3, 0.5], True, True),
    "too_few_fractions_explicit_optional": ([1.0], True, True),
}

CHILD_TIMEOUT_S = 120


def run_case(case_name):
    fractions, set_optional_parameters, _ = CASES[case_name]
    sim = gate.Simulation()
    sim.g4_verbose = False
    sim.number_of_threads = 1
    sim.random_seed = 1234
    sim.world.size = [1 * m, 1 * m, 1 * m]

    source = sim.add_source("PositroniumSource", "source")
    source.number_of_primaries = 1000
    source.position.type = "sphere"
    source.position.radius = 1 * cm

    # every parameter except 'fractions' describes 2 channels
    source.channels_from_fractions.fractions = fractions
    source.channels_from_fractions.decay_kinds = ["k2Gamma", "k3Gamma"]
    source.positronium_lifetimes = [0.122 * ns, 0.122 * ns]
    source.prompt_photon_probabilities = [0.0, 0.0]
    source.prompt_photon_energies = [1.244 * MeV, 1.244 * MeV]
    if set_optional_parameters:
        source.mean_positron_range = [0.0, 0.0]
        source.electron_capture_probabilities = [0.0, 0.0]

    sim.run()


def check_case(case_name):
    _, _, expected_fatal = CASES[case_name]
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
        __file__, "gate_test140_positronium_fractions_length", output_folder="test140"
    )
    print("Starting")

    is_ok = True
    for name in CASES:
        is_ok = check_case(name) and is_ok

    utility.test_ok(is_ok)
