#!/usr/bin/env python3
################################################################################
#                                                                              #
# Copyright (C) 2023 Fondazione Istitito Italiano di Tecnologia (IIT)          #
# All Rights Reserved.                                                         #
#                                                                              #
################################################################################

################################################################################

from pathlib import Path
import os
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]

EXCLUDED_DIRS = {
    "experimentalSetups",
    "robots-icebox",
    "iCubTemplates",
    "tests",
}


def get_mc_versions(robot_dir):
    versions = set()

    for mec_file in sorted(robot_dir.rglob("*-mec.xml")):
        root = ET.parse(mec_file).getroot()

        for param in root.iter("param"):
            if param.get("name") == "MotioncontrolVersion":
                versions.add(int(param.text.strip()))

    return versions


def classify_robots():
    robots_v6 = []
    robots_v7 = []

    for robot_dir in sorted(ROOT.iterdir()):

        if not robot_dir.is_dir():
            continue

        if robot_dir.name.startswith("."):
            continue

        if robot_dir.name in EXCLUDED_DIRS:
            continue

        if not (robot_dir / "CMakeLists.txt").is_file():
            continue

        versions = get_mc_versions(robot_dir)

        if any(version < 1 or version > 7 for version in versions):
            raise ValueError(
                f"{robot_dir.name}: unsupported MC versions {versions}"
            )

        if versions == {7}:
            robots_v7.append(robot_dir.name)
        else:
            robots_v6.append(robot_dir.name)

            if len(versions) > 1:
                print(
                    f"WARNING: {robot_dir.name} has mixed "
                    f"MC versions {sorted(versions)}. "
                    "Assigned to v6."
                )

        print(f"{robot_dir.name}: {sorted(versions) or 'N/A'}")

    return robots_v6, robots_v7


if __name__ == "__main__":

    robots_v6, robots_v7 = classify_robots()

    print("\nMC v6 robots:")
    print("\n".join(robots_v6))

    print("\nMC v7 robots:")
    print("\n".join(robots_v7))

    print(f"\nTotal v6 robots: {len(robots_v6)}")
    print(f"Total v7 robots: {len(robots_v7)}")

    if not robots_v6 and not robots_v7:
        raise RuntimeError("No robots found")

    # Export lists as GitHub Actions outputs.
    # Semicolon-separated format is compatible with CMake lists.
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            output.write(f"robots_v6={';'.join(robots_v6)}\n")
            output.write(f"robots_v7={';'.join(robots_v7)}\n")
