#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Review item B2: the number of generated events reported by the source
(GetTotalGeneratedEvents, used e.g. by the progress reporting) must equal
the number of primaries, i.e. events must not be counted twice.
"""

import opengate as gate
from opengate.tests import utility

# Units
MeV = gate.g4_units.MeV
m = gate.g4_units.m
cm = gate.g4_units.cm
ns = gate.g4_units.ns

NUMBER_OF_PRIMARIES = 1000


def user_hook_generated_events(simulation_engine):
    # same summation as in opengate/userhooks.py
    source_engine = simulation_engine.source_engine
    total_events = 0
    if source_engine.g4_master_source_manager:
        total_events += source_engine.g4_master_source_manager.GetTotalGeneratedEvents()
    for mgr in source_engine.g4_thread_source_managers:
        total_events += mgr.GetTotalGeneratedEvents()
    simulation_engine.user_hook_log["total_generated_events"] = total_events


if __name__ == "__main__":
    paths = utility.get_default_test_paths(
        __file__, "gate_test140_positronium_generated_events", output_folder="test140"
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

    # test source
    source = sim.add_source("PositroniumSource", "source")
    source.number_of_primaries = NUMBER_OF_PRIMARIES
    source.position.type = "sphere"
    source.position.radius = 1 * cm

    source.channels_from_fractions.fractions = [1.0]
    source.channels_from_fractions.decay_kinds = ["k2Gamma"]
    source.positronium_lifetimes = [0.122 * ns]
    source.prompt_photon_probabilities = [0.0]
    source.prompt_photon_energies = [1.244 * MeV]

    # actors
    stats = sim.add_actor("SimulationStatisticsActor", "Stats")

    sim.user_hook_after_run = user_hook_generated_events

    # start simulation
    sim.run()
    print(stats)

    total_generated_events = sim.user_hook_log.total_generated_events
    events_in_stats = stats.user_output.stats.merged_data.events

    is_ok = utility.print_test(
        events_in_stats == NUMBER_OF_PRIMARIES,
        f"Statistics actor: {events_in_stats} events (expected {NUMBER_OF_PRIMARIES})",
    )
    is_ok = (
        utility.print_test(
            total_generated_events == NUMBER_OF_PRIMARIES,
            f"Source GetTotalGeneratedEvents: {total_generated_events} "
            f"(expected {NUMBER_OF_PRIMARIES})",
        )
        and is_ok
    )

    utility.test_ok(is_ok)
