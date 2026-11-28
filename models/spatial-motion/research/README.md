# Reproduce the spatial checkpoint

The original fit used three public recording sources. The cohort file lists every required file, source group, training role and checksum. You can obtain the original recordings from the named sources. The external MoVi video and optical data are unnecessary for refitting. [Source inventory](cohort.json) · [Terms and credits](../NOTICE.md)

Use a Python environment with NumPy, ezc3d, c3d, PyTorch and safetensors. Run these commands in this research folder. The tools write to a new `spatial-work` directory under the current folder. You can select another location using the environment variable `SPATIAL_WORK`. Keep the same working directory and environment setting across all commands.

- Run `python prepare.py CMU /path/to/CMU`. Extract the CMU C3D archives into that source folder first. The program locates each registered file by name and checksum.
- Run `python prepare.py Georgia /path/to/Georgia`. Keep the participant directory names, such as AB02, and the original normal_walk_1.c3d names.
- Run `python prepare.py Overground /path/to/version-8-walking.zip` with the original Schreiber and Moissenet archive. Each command reads the fitting and tuning recordings. The optional `--include-check` adds the separate source checks. The ten original overground reserve participants are outside the inventory.
- Run `python windows.py CMU source`, `python windows.py Georgia source` and `python windows.py Overground source` to build the examples. The muscle scaling uses fitting records only.
- Run `python refit.py --prior /path/to/camera-motion.safetensors --threads 8`. Supply the earlier human image checkpoint linked below. The tested CPU route uses eight threads and FP32. The tool verifies the starting weights, picks its checkpoint using the source validation data, and saves the weights, linear coefficients and fitting record under `spatial-work/fit`. Repeating the same command resumes a saved run or verifies its finished output.

The initial image weights are the compact human camera model from the preceding release. The released spatial checkpoint had 9,000 selected updates and SHA-256 56af95edf426e9b3d8047cb8a67608feb59e11cbe0d127a64d7e0014151ff70d. Numerical libraries and CPU architecture can affect exact reproduction. The routine checks the prepared source bytes before fitting. [Initial camera weights](https://github.com/eliminatenoise/NeuroTranslation/blob/6c39c52a2685ec2967d443db13e204987615f18f/models/camera-motion/camera-motion.safetensors) · [Source recipe](protocol.json)
