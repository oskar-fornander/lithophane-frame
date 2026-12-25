# Lithophane Frame (Litofaniram)

*Oskar Fornander, 2026*

**Under development ...**


This is a project for making a lithophane frame or lightbox to show 3D-printed lithophanes generated from images.

Explore the hardware folder to see how you can build your own and run the code in the software folder to generate your own stl-files of lithophanes to 3D-print for this lithophane frame.

## Installation instructions

...

# How to use the software

## Pictures
- Aspect ratio: 16:9
- width x height: 208 x 117
- Portrait images turned 90 degrees before processing
- Frame width and thickness: 5mm
- min and max thickness of picture: [0.4, 2.2]

- Create a .stl-file with python script

- One picture takes about 70g of filament


## Script


`uv run lithophane`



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
git clone https://github.com<DITT-ANVÄNDARNAMN>/<DITT-REPO>.git
git clone https://github.com/oskar-fornander/lithophane-frame.git
cd lithophane-frame/software/lithophane-generator
uv tool install --editable .
```

## Usage
```bash
lithophane-generator path/to/image.jpg
lithophane-generator --help
```

Usage: `lithophane-generator [OPTIONS] {image}`
                                                                                
Create 3D-printable lithophane stl-file from image.  Image must be in          
aspect-ratio 16:9 (or is cropped). Specify the number of grayscale levels,     
each is 0.2mm thick, the thinnest is set to 0.4mm (two layers in print).       
                                                                                
```
╭─ Arguments ──────────────────────────────────────────────────────────────────╮
│ *    image      <file>  Path to image file [required]                        │
╰──────────────────────────────────────────────────────────────────────────────╯
╭─ Options ────────────────────────────────────────────────────────────────────╮
│ --output       -o      <file>                (Path and) name on generated    │
│                                              stl-file. Default:              │
│                                              <image_name>.stl in current     │
│                                              folder.                         │
│ --levels       -l      <int>                 Number of grayscale levels of   │
│                                              print                           │
│                                              [default: 9]                    │
│ --normalize    -n      <bool>                Normalize grayscale to range    │
│                                              from 0 to 255                   │
│                                              [default: True]                 │
│ --orientation  -o      <landscape|portrait>  Orientation of photo            │
│                                              (landscape|portrait)            │
│                                              [default: landscape]            │
│ --help                 <bool>                Show this message and exit.     │
╰──────────────────────────────────────────────────────────────────────────────╯
```

