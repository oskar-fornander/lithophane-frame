# Lithophane Frame

*Oskar Fornander, 2026*

This project provides a frame and lightbox for displaying 3D-printed lithophanes generated from images. It comes in three sizes: 16:9, 4:3 and 1:1, and supports both landscape and portrait orientations.

The front frame attaches magnetically to the lightbox body, making it easy to swap lithophane prints whenever you like. It features integrated mounting for a COB LED strip, a rotary dimmer for adjustable brightness, and USB-C power connections.

Explore the `hardware` folder to learn how to build your own frame, and use the code in the `software` folder to generate STL files of lithophanes ready for 3D printing.

Want to tweak the dimensions, port cutouts or tolerances? This project is fully open source under the MIT License.

- **Edit in CAD:** Open the parametric [Onshape source document](https://cad.onshape.com/documents/cec7c338e3709ae85926368d/w/7eb4d09ee46c57606ac31223/e/b9d69005c55d55183907af4f?configuration=List_k3EXiqlNmNaaE0%3DDefault&renderMode=0&uiState=6b3544b0aee67b49109a211f) and select **Make a copy** to customize the design using the built-in configuration options.

## Usage

Use this tool to generate 3D-printable lithophane STL files from image files. The input image should have the correct aspect ratio, specified using `--aspect-ratio`, otherwise it will be cropped automatically. The orientation can be set to either landscape or portrait.

Specify the number of grayscale levels to use. Each level corresponds to a thickness increment of 0.2 mm, with the thinnest (white) areas set to 0.4 mm (two print layers).

Provide a path to an image file, or use an image in the current directory. The process pauses to let you review the result before proceeding. For best results, crop the image roughly before starting.

```bash
lithophane-generator path/to/image.jpg [options]
lithophane-generator --help
```

### Options

| Option | Short | Description |
|---|---|---|
| `--orientation` | `-o` | Orientation of the lithophane: `landscape` (default) or `portrait`. |
| `--aspect-ratio` | `-r` | Aspect ratio of the printable image: `4:3` (default), `16:9` or `1:1`. |
| `--output` | `-f` | Output path and filename for the generated STL file. Defaults to the input image filename in the current directory. |
| `--levels` | `-l` | Number of grayscale levels used to determine the lithophane thickness. |
| `--normalize` | `-n` | Normalize the grayscale values to the full range of 0–255. |
| `--help` | | Show help information. |

## Installation

This CLI tool is located in `software/lithophane-generator` and can be installed globally directly from GitHub.

### Recommended: Using `uv`

```bash
uv tool install "git+https://github.com/oskar-fornander/lithophane-frame.git#subdirectory=software/lithophane-generator"
```

### Alternative: Using `pipx`

```bash
pipx install "git+https://github.com/oskar-fornander/lithophane-frame.git#subdirectory=software/lithophane-generator"
```

### Local Development

Clone the repository and install the package in editable mode:

```bash
git clone https://github.com/oskar-fornander/lithophane-frame.git
cd lithophane-frame/software/lithophane-generator
uv tool install --editable .
```
