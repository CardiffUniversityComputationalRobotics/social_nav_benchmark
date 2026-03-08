import os
from glob import glob
from setuptools import find_packages, setup

package_name = "social_nav_benchmark"

setup(
    name=package_name,
    version="0.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        # ! TIDUP PLANNER
        (
            os.path.join("share", package_name, "launch", "tidup_nav_stack"),
            glob(os.path.join("launch/tidup_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "tidup_nav_stack"),
            glob(os.path.join("config/tidup_nav_stack", "*.yaml")),
        ),
        # ! SMF PLANNER
        (
            os.path.join("share", package_name, "launch", "smf_nav_stack"),
            glob(os.path.join("launch/smf_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "smf_nav_stack"),
            glob(os.path.join("config/smf_nav_stack", "*.yaml")),
        ),
        # ! ESC PLANNER
        (
            os.path.join("share", package_name, "launch", "esc_nav_stack"),
            glob(os.path.join("launch/esc_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "esc_nav_stack"),
            glob(os.path.join("config/esc_nav_stack", "*.yaml")),
        ),
        # ! KINO SMF PLANNER
        (
            os.path.join("share", package_name, "launch", "kino_smf_nav_stack"),
            glob(os.path.join("launch/kino_smf_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "kino_smf_nav_stack"),
            glob(os.path.join("config/kino_smf_nav_stack", "*.yaml")),
        ),
        # ! SFM PLANNER
        (
            os.path.join("share", package_name, "launch", "sfm_nav_stack"),
            glob(os.path.join("launch/sfm_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "sfm_nav_stack"),
            glob(os.path.join("config/sfm_nav_stack", "*.yaml")),
        ),
        # ! PSMM PLANNER
        (
            os.path.join("share", package_name, "launch", "psmm_nav_stack"),
            glob(os.path.join("launch/psmm_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "psmm_nav_stack"),
            glob(os.path.join("config/psmm_nav_stack", "*.yaml")),
        ),
        # ! CADRL PLANNER
        (
            os.path.join("share", package_name, "launch", "cadrl_nav_stack"),
            glob(os.path.join("launch/cadrl_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "cadrl_nav_stack"),
            glob(os.path.join("config/cadrl_nav_stack", "*.yaml")),
        ),
        # ! DWB PLANNER
        (
            os.path.join("share", package_name, "launch", "dwb_nav_stack"),
            glob(os.path.join("launch/dwb_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "dwb_nav_stack"),
            glob(os.path.join("config/dwb_nav_stack", "*.yaml")),
        ),
        # ! HATEB PLANNER
        (
            os.path.join("share", package_name, "launch", "hateb_nav_stack"),
            glob(os.path.join("launch/hateb_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "hateb_nav_stack"),
            glob(os.path.join("config/hateb_nav_stack", "*.yaml")),
        ),
        # ! NAVISTAR PLANNER
        (
            os.path.join("share", package_name, "launch", "navistar_nav_stack"),
            glob(os.path.join("launch/navistar_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "navistar_nav_stack"),
            glob(os.path.join("config/navistar_nav_stack", "*.yaml")),
        ),
        # ! DRLVO PLANNER
        (
            os.path.join("share", package_name, "launch", "drlvo_nav_stack"),
            glob(os.path.join("launch/drlvo_nav_stack", "*.launch.py")),
        ),
        (
            os.path.join("share", package_name, "config", "drlvo_nav_stack"),
            glob(os.path.join("config/drlvo_nav_stack", "*.yaml")),
        ),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="sasm",
    maintainer_email="sasilva1998@gmail.com",
    description="TODO: Package description",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            # ! SMF PLANNER
            "smf_nav_stack_requester = social_nav_benchmark.smf_nav_stack.smf_nav_stack_requester:main",
            # ! ESC PLANNER
            "esc_nav_stack_requester = social_nav_benchmark.esc_nav_stack.esc_nav_stack_requester:main",
            # ! KINO PLANNER
            "kino_smf_nav_stack_requester = social_nav_benchmark.kino_smf_nav_stack.kino_smf_nav_stack_requester:main",
            # ! TIDUP PLANNER
            "tidup_nav_stack_requester = social_nav_benchmark.tidup_nav_stack.tidup_nav_stack_requester:main",
            # ! SFM PLANNER
            "sfm_nav_stack_requester = social_nav_benchmark.sfm_nav_stack.sfm_nav_stack_requester:main",
            # ! PSMM PLANNER
            "psmm_nav_stack_requester = social_nav_benchmark.psmm_nav_stack.psmm_nav_stack_requester:main",
            # ! CADRL PLANNER
            "cadrl_nav_stack_requester = social_nav_benchmark.cadrl_nav_stack.cadrl_nav_stack_requester:main",
            # ! HATEB PLANNER
            "hateb_nav_stack_requester = social_nav_benchmark.hateb_nav_stack.hateb_nav_stack_requester:main",
            # ! NAVISTAR PLANNER
            "navistar_nav_stack_requester = social_nav_benchmark.navistar_nav_stack.navistar_nav_stack_requester:main",
        ],
    },
)
