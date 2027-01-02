# nanopub-cito-creator

## Overview
The nanopub-cito-creator project is a GUI application designed to facilitate the creation of [citation ontologies (CiTOs)](https://sparontologies.github.io/cito/current/cito.html) from academic papers. It interacts with the CrossRef API to retrieve cited papers and allows users to select citation types for each cited work. The application then generates and publishes a nanopublication containing the selected citations.

## Installation

### Installation with PyPi

This description assumes a Linux or OSX environment - for Windows, consult [the
Python documentation](https://docs.python.org/3/library/venv.html), it is similar
to Linux/OSX.

- create a virtual environment with `python3 -m venv <path>`
- activate the environment `source <path>/bin/activate`
- install the nanopub-cito-creator with `pip install nanopub-cito-creator`

### Installation with Conda

Once this project is on conda-forge, a description for installing with Conda
will be provided.

## Usage

### Preparation

In order to work, a nanopub setup has to be performed.

1. If not already registered, a registration with the Nanopublication framework has to
   be performed. [This slide set shows how.](https://saranjeetkaur.github.io/nanopub_101/#/title-slide)
2. Next, this program relies on the [nanopub Python library](https://github.com/Nanopublication/nanopub-py). This brings the `np` program, which is installed alongside this program. Run `np setup` if you have never run `np setup` before. This command will guide you through the nanopub setup on your computer. If you ran this setup command before, e.g. on a different computer, copy the generated setup directory (on Linux usually `~/.nanpub`) and adjust the HOME directory in the setup configuration manually.

### Running the Program

To start the application, run the following command:

```
cito_creator -h
```

If started without any flags, the application will start its main window. 

The `--doi` flag can be provided to indicate a DOI for which the Citation
Ontology shall be created. If omitted, the DOI can be indicated in the main
window, too.

It is possible to start it (on Linux) with `--no-gui`. 

For every reference available by crossref, a dialogue will appear from which you can select the fitting Citation Ontology catagories. In GUI mode you have to tick the `Use the Test Server` or the Nanopublication will be on the main server automatically. Selecting `--test-server` on the command line has the same result.

## Contributing
Contributions to the nanopub-cito-creator project are welcome! Please feel free to submit issues or pull requests.

## License
This project is licensed under the Apache License. See the LICENSE file for more details.
