"""Setup script for JumpCutter package."""

from setuptools import find_packages, setup

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="jumpcutter",
    version="1.0.0",
    author="carykh (original)",
    description="Automatically remove silent portions from videos",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/carykh/jumpcutter",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Video",
    ],
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.20.0",
        "scipy>=1.7.0",
        "audiotsm>=0.1.2",
        "Pillow>=8.0.0",
    ],
    entry_points={
        "console_scripts": [
            "jumpcutter=jumpcutter.cli:main",
        ],
    },
)
