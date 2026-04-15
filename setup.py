import os
from glob import glob
from setuptools import find_packages, setup

package_name = "social_nav_benchmark"
nav_stack_names = (
    "tidup",
    "smf",
    "esc",
    "kino_smf",
    "sfm",
    "psmm",
    "cadrl",
    "dwb",
    "hateb",
    "navistar",
    "drlvo",
)

data_files = [
    ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
    ("share/" + package_name, ["package.xml"]),
    (
        os.path.join("share", package_name, "launch"),
        glob(os.path.join("launch", "*.launch.py")),
    ),
]

for nav_stack_name in nav_stack_names:
    nav_stack_folder = f"{nav_stack_name}_nav_stack"
    data_files.extend(
        [
            (
                os.path.join("share", package_name, "launch", "nav_stacks", nav_stack_folder),
                glob(os.path.join("launch", "nav_stacks", nav_stack_folder, "*.launch.py")),
            ),
            (
                os.path.join("share", package_name, "config", nav_stack_folder),
                glob(os.path.join("config", nav_stack_folder, "*.yaml")),
            ),
        ]
    )

console_scripts = [
    (
        f"{nav_stack_name}_nav_stack_requester = "
        f"social_nav_benchmark.{nav_stack_name}_nav_stack."
        f"{nav_stack_name}_nav_stack_requester:main"
    )
    for nav_stack_name in nav_stack_names
]

setup(
    name=package_name,
    version="0.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=data_files,
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="sasm",
    maintainer_email="sasilva1998@gmail.com",
    description="TODO: Package description",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": console_scripts,
    },
)
