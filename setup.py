from setuptools import setup, find_packages

setup(
    name="gh-pulls-summary",
    version="1.0.0",
    description="A tool to fetch and summarize GitHub pull requests.",
    author="Naveen Malik",
    author_email="jewzaam@gmail.com",
    packages=find_packages(),
    py_modules=["gh_pulls_summary"],  # Reference the module directly
    install_requires=[
        "requests",
        "argcomplete",
    ],
    entry_points={
        "console_scripts": [
            "gh-pulls-summary=gh_pulls_summary:cli",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.6",
)