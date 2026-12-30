# Lithophane Frame 

*Oskar Fornander, 2026*

This is a project for making a lithophane frame or lightbox to show 3D-printed lithophanes generated from images. It comes in three sizes: 16:9, 4:3 and 1:1.

Explore the hardware folder to see how you can build your own and run the code in the software folder to generate your own stl-files of lithophanes to 3D-print for this lithophane frame.

Want to tweak the dimensions, port cutouts, or tolerances? This project is completely open-source under the MIT License:
• **Edit in CAD**: Open the parametric [Onshape Source Document](https://cad.onshape.com/documents/cec7c338e3709ae85926368d/w/7eb4d09ee46c57606ac31223/e/b9d69005c55d55183907af4f?configuration=List_k3EXiqlNmNaaE0%3DDefault&renderMode=0&uiState=6b3544b0aee67b49109a211f) and click Make a copy to customize it using the built-in configuration menu.


## Usage
Use this tool to create 3D-printable lithophane stl-file from an image file. Image must be in the correct aspect ratio set with --aspect-ratio or it will be cropped, and the orientation is specified as landscape or portrait. Specify the number of grayscale levels, each is 0.2mm thick, the thinnest (white) is set to 0.4mm (two layers in print). Specify path to image or use file in current folder. The process halts to let you review the result before proceeding. Best result if you crop the image roughly before start.

```bash
lithophane-generator path/to/image.jpg [options]
lithophane-generator --help
```

### options

|option|short|description|
|---------------|---------------|---------------|
|`--orientation`|`-o`|Orientation of target photo: landscape (default) or portrait.|
||||
|`--aspect-ratio`|`-r`|Set the aspect ratio for the printable image file: '4:3' (default), '16:9' or '1:1'.|
||||
|`--output`|`-f`|(Path and) name on generated stl-file. Defaults to same name as input image file in current folder.|
||||
|`--levels`|`-l`|Number of grayscale levels of print.|
||||
|`--normalize`|`-n`|Normalize greayscale to range from 0 to 255.|
||||
|`--help`||Show help.|
||||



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
Clone the repository and install in editable mode:
```bash
git clone https://github.com/oskar-fornander/lithophane-frame.git
cd lithophane-frame/software/lithophane-generator
uv tool install --editable .
```

