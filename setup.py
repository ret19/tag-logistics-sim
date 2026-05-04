from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="fob-logistics-simulator",
    version="1.1.0",
    author="FOB Development Team",
    description="FOB物流仿真系统",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/fob-logistics-simulator",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=[
        "networkx>=3.0",
        "numpy>=1.24.0",
        "pydantic>=2.0.0",
        "typing-extensions>=4.0.0",
    ],
    entry_points={
        "console_scripts": [
            "fob-simulator=main:main",
        ],
    },
)
