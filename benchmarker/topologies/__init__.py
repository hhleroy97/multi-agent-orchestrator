"""Topology implementations for the agent benchmark."""

from benchmarker.topologies.single import run as run_single
from benchmarker.topologies.star import run as run_star
from benchmarker.topologies.pipeline import run as run_pipeline
from benchmarker.topologies.mesh import run as run_mesh

TOPOLOGY_RUNNERS = {
    "single": run_single,
    "star": run_star,
    "pipeline": run_pipeline,
    "mesh": run_mesh,
}
