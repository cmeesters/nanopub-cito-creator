# nanopub-cito-creator

## Overview
The nanopub-cito-creator project is a GUI application designed to facilitate the creation of citation ontologies (CiTOs) from academic papers. It interacts with the CrossRef API to retrieve cited papers and allows users to select citation types for each cited work. The application then generates and publishes a nanopublication containing the selected citations.

## Usage
To start the application, run the following command:

```
cito_creator -h
```

If started without any flags, the application will start it's main window. 

The `--doi` flag can be provided to indicate a DOI for which the Citation
Ontology shall be created. If ommitted, the DOI can be indicated in the main
window, too.

It is possible to start it (on Linux) with `--no-gui`. 

## Installation

### Installation with PyPi

This description assumes a Linux or OSX environment - for Windows, consult [the
Python documention](https://docs.python.org/3/library/venv.html), it is similar
to Linux/OSX.

- create a virtual environment with `python3 -m venv <path>`
- activate the environment `source <path>/bin/activate`
- install the nanopub-cito-creator with `pip install nanopub-cito-creator`

### Installation with Conda

Once this project is on conda-forge, a description for installing with Conda
will be provided.


## Contributing
Contributions to the nanopub-cito-creator project are welcome! Please feel free to submit issues or pull requests.

## License
This project is licensed under the Apache License. See the LICENSE file for more details.
