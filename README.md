# Getting Started With Isaac Sim

NOTICE AND DISCLAIMER: This software automatically retrieves, accesses or interacts with external materials. Those retrieved materials are not distributed with this software and are governed solely by separate terms, conditions and licenses. You are solely responsible for finding, reviewing and complying with all applicable terms, conditions, and licenses, and for verifying the security, integrity and suitability of any retrieved materials for your specific use case. This software is provided "AS IS", without warranty of any kind. The author makes no representations or warranties regarding any retrieved materials, and assumes no liability for any losses, damages, liabilities or legal consequences from your use or inability to use this software or any retrieved materials. Use this software and the retrieved materials at your own risk.

## Configuration

### uv
This repository uses [uv](https://docs.astral.sh/uv/) for dependency management. If you're new to uv, you don't need to know much more than the commands we use in the [build instructions](#How-to-Build). We recommend [installing uv](https://docs.astral.sh/uv/getting-started/installation/).

### Git LFS
This repository uses Git Large File Storage to store images, videos, and USD content. To ensure a frictionless process, make sure you have it installed before cloning the repository.

**Install:**
```
git lfs install
```

## How to Build
1. `uv run sphinx-build -M html docs/ docs/_build/`
1. `uv run python -m http.server 8000 -d docs/_build/html/`
1. In a web browser, open `http://localhost:8000`

## Update dependencies
```
uv lock --upgrade
```

## Contributing
This project is currently not accepting contributions. To report a bug or share feedback, please open an issue on GitHub. All participation, including bug reports and feedback, is governed by our [Code of Conduct](CODE_OF_CONDUCT.md).

## License
This repository is licensed under the Apache License 2.0. See [LICENSE](./LICENSE).

### Third-party content
These subfolders hold third-party material under its own license. The full list, including the packages that the course asks you to install, is in [THIRD_PARTY_NOTICES](./THIRD_PARTY_NOTICES).

- **Microduck meshes (Pollen Robotics), Apache License 2.0:** `course-files/robot-import/urdf/meshes/`. License: [course-files/robot-import/urdf/meshes/LICENSE](./course-files/robot-import/urdf/meshes/LICENSE). Notice: [course-files/robot-import/urdf/meshes/NOTICE](./course-files/robot-import/urdf/meshes/NOTICE).
- **three.js, MIT License:** `docs/_static/interactive/vendor/three/`. License: [docs/_static/interactive/vendor/three/LICENSE](./docs/_static/interactive/vendor/three/LICENSE).

Pre-trained ONNX model checkpoints and pre-rendered synthetic evaluation datasets are omitted from this initial release and planned for a follow-up update. The included generation and training scripts let you build the datasets and models locally.

This release also omits the tutorial screenshots and video clips, and builds the docs with `pydata-sphinx-theme`. All lesson text, scripts, USD scenes and diagrams are included.

## Security
To report a security issue, see [SECURITY.md](./SECURITY.md).
