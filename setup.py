import os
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

def collect_data_files(source_dir, install_dir, suffixes):
    collected_data_files = []

    for root, dirnames, filenames in os.walk(source_dir):
        dirnames.sort()
        matched_files = sorted(
            os.path.join(root, filename)
            for filename in filenames
            if filename.endswith(suffixes)
        )
        if not matched_files:
            continue

        relative_root = os.path.relpath(root, source_dir)
        target_dir = (
            install_dir
            if relative_root == "."
            else os.path.join(install_dir, relative_root)
        )
        collected_data_files.append((target_dir, matched_files))

    return collected_data_files


data_files = [
    ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
    ("share/" + package_name, ["package.xml"]),
]

data_files.extend(
    collect_data_files(
        "launch",
        os.path.join("share", package_name, "launch"),
        (".launch.py",),
    )
)
data_files.extend(
    collect_data_files(
        "config",
        os.path.join("share", package_name, "config"),
        (".yaml", ".yml"),
    )
)

console_scripts = [
    (
        f"{nav_stack_name}_nav_stack_requester = "
        f"social_nav_benchmark.{nav_stack_name}_nav_stack."
        f"{nav_stack_name}_nav_stack_requester:main"
    )
    for nav_stack_name in nav_stack_names
]
console_scripts.append(
    "benchmark_manager = social_nav_benchmark.benchmark_manager:main"
)

setup(
    name=package_name,
    version="0.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=data_files,
    install_requires=["setuptools", "PyYAML"],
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
