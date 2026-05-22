from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="tag-logistics-sim",
    version="2.0.0",
    author="Tag Logistics Sim contributors",
    description="Tag-driven logistics simulation engine",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/RET19/tag-logistics-sim",
    packages=find_packages(),
    py_modules=["main"],
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=[
        "networkx>=3.0",
        "pydantic>=2.0.0",
        "typing-extensions>=4.0.0",
    ],
    extras_require={
        "web": ["flask>=2.3.0", "flask-cors>=4.0.0"],
    },
    entry_points={
        "console_scripts": [
            "tag-logistics-sim=main:main",
        ],
    },
)
