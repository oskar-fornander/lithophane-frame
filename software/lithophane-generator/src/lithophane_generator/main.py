# lithophane-generator, Oskar Fornander 2026
# Create lithophane from image for printing on 3D-printer.

import sys
import typer
from enum import Enum
from pathlib import Path
import numpy as np
from stl import mesh
from PIL import Image, ImageOps
import json


WIDTH = 208  # Fixed width of the lithophane, only height varies with aspect ratio

class Orientation(str, Enum):
    landscape = 'landscape'
    portrait = 'portrait'

class AspectRatio(str, Enum):
    ratio_4_3 = '4:3'
    ratio_16_9 = '16:9'
    ratio_1_1 = '1:1'

def generate(
    image: Path = typer.Argument(..., exists=True, file_okay=True, dir_okay=False, readable=True, help='Path to image file'),
    orientation: Orientation = typer.Option(Orientation.landscape, '--orientation', '-o', help='Orientation of photo'),
    desired_aspect_ratio: AspectRatio = typer.Option(AspectRatio.ratio_4_3, '--aspect-ratio', '-r', help="Set the aspect ratio for the printable image file"),
    output: Path | None = typer.Option(None, '--output', '-f', dir_okay=False, writable=True, help='(Path and) name on generated stl-file. Default: <image_name>.stl in current folder.'),
    levels: int = typer.Option(9, '--levels', '-l', help='Number of grayscale levels of print'),
    normalize: bool = typer.Option(True, '--normalize', '-n', help='Normalize grayscale to range from 0 to 255'),
    ):
    """Create 3D-printable lithophane stl-file from image. 
    Image must be in the correct aspect-ratio, selected with --aspect-ratio and --orientation, (or is cropped).
    Specify the number of grayscale levels, each is 0.2mm thick, the thinnest is set to 0.4mm (two layers in print).
    """

    # Hanlde output file
    if output is None:
        output = Path(f"{image.stem}.stl")
    if output.suffix.lower() != '.stl':
        output = Path(f"{output.stem}.stl")
    if output.exists():
        typer.confirm(f"The file '{output}' already exists. Overwrite?", abort=True)
    output.parent.mkdir(parents=True, exist_ok=True)


    # Check levels
    if levels < 2:
        print(f"Too few grayscale-levels given ({levels})")
        return
    if levels > 20:
        print(f"Too many grayscale-levels given ({levels})")
        return

    # Set aspect ratio
    print(desired_aspect_ratio)
    aspect_ratio = 1
    if desired_aspect_ratio == AspectRatio.ratio_4_3:
        aspect_ratio = 4 / 3
    elif desired_aspect_ratio == AspectRatio.ratio_16_9:
        aspect_ratio = 16 / 9
    elif desired_aspect_ratio == AspectRatio.ratio_1_1:
        aspect_ratio = 1.0

    # Calculate dimensions
    width = WIDTH  # This value is fixed
    height = int(width / aspect_ratio)  # Set width and height of printed lithophane, in millimeters 
    if orientation == Orientation.portrait:
        width, height = height, width  # Swap values for width and height if portrait
        aspect_ratio = 1 / aspect_ratio

    thickness_min = 0.4  # Minimum and maximum thickness of 3D print in mm
    thickness_max = thickness_min + (levels - 1) * 0.2
    frame_width = 5  # Width of frame in mm. This value is fixed.
    thickness_frame = 5.0  # This value is fixed.

    resolution = 2  # Resolution is points per mm
    w, h = width * resolution, height * resolution  # Width and height in grid points (pixels in image)
    m = frame_width * resolution  # Width of frame in points
    thickness_min *= resolution  # Compensate for resolution
    thickness_max *= resolution
    thickness_frame *= resolution


    print(f"Create '{output.resolve().name}' från '{image.resolve().name}' with {levels} levels of grayscale (thickness: 0.4-{round(0.2 + levels * 0.2, 1)}mm).")

    ## Import and process image

    # 1. Open image
    img = Image.open(image)
    img_original = img

    def crop_to_aspect_ratio(img, target_ratio=aspect_ratio):
        width, height = img.size
        current_ratio = width / height

        if abs(current_ratio - target_ratio) < 0.01:
            return img  # Already correct format

        if current_ratio > target_ratio:
            # Image is too wide -> cut the sides   
            new_width = int(height * target_ratio)
            left = (width - new_width) // 2
            box = (left, 0, left + new_width, height)
        else:
            # Image is too high -> cut top and bottom
            new_height = int(width / target_ratio)
            top = (height - new_height) // 2
            box = (0, top, width, top + new_height)

        print(f"Cropped image from {width}x{height} to {box[2]-box[0]}x{box[3]-box[1]}")
        return img.crop(box)

    def quantize_grayscale(img: Image.Image, levels: int) -> Image.Image:
        # Convert to grayscale (0-255)
        gray = img.convert("L") # ("L" = Luminance, values 0 to 255)
        # Normalize grayscale to span from 0 to 255
        if normalize:
            gray = ImageOps.autocontrast(gray, cutoff=1)
        # Create a table mapping 0-255 to desired number of equal levels
        step = 255 / (levels - 1)
        lut = [round(round(i / step) * step) for i in range(256)]
        return gray.point(lut)

    img = crop_to_aspect_ratio(img, aspect_ratio)

    # 2. Scale down the image with kept aspect ratio 
    # Resampling.LANCZOS gives the clearest rsult when down scaling
    img.thumbnail((w, h), Image.Resampling.LANCZOS)

    # 3. Convert to grayscale 
    img = quantize_grayscale(img, levels)


    if typer.confirm("\nPreview image after processing before creating STL-file?", default=True):
        # img.show()
        show_side_by_side(img_original, img)
    typer.confirm("Continue?", default=True, abort=True)

    # (Optional) Mirror vertically since y=0 in images is at top, while y=0 in 3D coordinate systems usually is at bottom
    img = ImageOps.flip(img)

    # 4. Read size and pixel values
    w_, h_ = img.size
    print(f"New dimensions of the image: {w_} x {h_} pixels")

    # Find min and max values in image to normalize values
    z_min, z_max = 255, 0
    for y in range(h):
        for x in range(w):
            value = img.getpixel((x, y))
            z_min = min(z_min, value)
            z_max = max(z_max, value)

    # Calculate all z-values for each pixel
    z_values = [[0 for i in range(h)] for j in range(w)]
    for y in range(h):
        for x in range(w):
            value = img.getpixel((x, y))
            value = 1 - (value - z_min) / (z_max - z_min)  # maps to interval [0, 1]
            z_values[x][y] = thickness_min + value * (thickness_max - thickness_min)

    #print(z_matris)
    # print(z_min, z_max)
    # print(z_values)

    #  ┌──┬┄
    #  │1╱│         Each rectangle is split in two triangles like this.
    #  │╱2│
    #  ├──┼┄
    #  ┆  ┆
    #  
    #  

    # Make triangles
    triangles = []
    for y in range(h - 1):
        for x in range(w - 1):
            # Triangles on the top side, with variable height, wounded counter clockwise viewed from the outside
            triangle1 = ((x, y, z_values[x][y]), (x, y + 1, z_values[x][y + 1]), (x + 1, y, z_values[x + 1][y]))
            triangle2 = ((x + 1, y + 1, z_values[x + 1][y + 1]), (x + 1, y, z_values[x + 1][y]), (x, y + 1, z_values[x][y + 1]))
            triangles.append(triangle1)
            triangles.append(triangle2)
            # Triangles on the bottom side, wounded counter clockwise viewed from the outside
            triangle1 = ((x, y, 0), (x + 1, y, 0), (x, y + 1, 0))
            triangle2 = ((x + 1, y + 1, 0), (x, y + 1, 0), (x + 1, y, 0))
            triangles.append(triangle1)
            triangles.append(triangle2)

    # Frame border around image
    for y in range(-m, h - 1 + m):
        for x in range(-m, w - 1 + m):
            if (0 <= x < w - 1) and (0 <= y < h - 1):  # For frame only
                continue
            # top side
            triangle1 = ((x, y, thickness_frame), (x + 1, y + 1, thickness_frame), (x + 1, y, thickness_frame))
            triangle2 = ((x, y, thickness_frame), (x, y + 1, thickness_frame), (x + 1, y + 1, thickness_frame))
            triangles.append(triangle1)
            triangles.append(triangle2)
            # bottom side
            triangle1 = ((x, y, 0), (x + 1, y + 1, 0), (x, y + 1, 0))
            triangle2 = ((x, y, 0), (x + 1, y, 0), (x + 1, y + 1, 0))
            triangles.append(triangle1)
            triangles.append(triangle2)

    # Outer side edges around lithophane
    for x in range(-m, w - 1 + m):
        # Top 
        triangle1 = ((x, -m, thickness_frame), (x + 1, -m, thickness_frame), (x + 1, -m, 0))
        triangle2 = ((x, -m, thickness_frame), (x + 1, -m, 0), (x, -m, 0))
        triangles.append(triangle1)
        triangles.append(triangle2)
        # Bottom 
        triangle1 = ((x, h - 1 + m, thickness_frame), (x, h - 1 + m, 0), (x + 1, h - 1 + m, 0))
        triangle2 = ((x, h - 1 + m, thickness_frame), (x + 1, h - 1 + m, 0), (x + 1, h - 1 + m, thickness_frame))
        triangles.append(triangle1)
        triangles.append(triangle2)
    for y in range(-m, h - 1 + m):
        # Left 
        triangle1 = ((-m, y, thickness_frame), (-m, y + 1, 0), (-m, y + 1, thickness_frame))
        triangle2 = ((-m, y, thickness_frame), (-m, y, 0), (-m, y + 1, 0))
        triangles.append(triangle1)
        triangles.append(triangle2)
        # Right 
        triangle1 = ((w - 1 + m, y, thickness_frame), (w - 1 + m, y + 1, 0), (w - 1 + m, y, 0))
        triangle2 = ((w - 1 + m, y, thickness_frame), (w - 1 + m, y + 1, thickness_frame), (w - 1 + m, y + 1, 0))
        triangles.append(triangle1)
        triangles.append(triangle2)

    # Inner side edges around lithophane
    for x in range(w - 1):
        # Top 
        triangle1 = ((x, 0, thickness_frame), (x + 1, 0, z_values[x + 1][0]), (x + 1, 0, thickness_frame))
        triangle2 = ((x, 0, thickness_frame), (x, 0, z_values[x][0]), (x + 1, 0, z_values[x + 1][0]))
        triangles.append(triangle1)
        triangles.append(triangle2)
        # Bottom 
        triangle1 = ((x, h - 1, thickness_frame), (x + 1, h - 1, z_values[x + 1][h - 1]), (x, h - 1, z_values[x][h - 1]))
        triangle2 = ((x, h - 1, thickness_frame), (x + 1, h - 1, thickness_frame), (x + 1, h - 1, z_values[x + 1][h - 1]))
        triangles.append(triangle1)
        triangles.append(triangle2)
    for y in range(h - 1):
        # Left 
        triangle1 = ((0, y, thickness_frame), (0, y + 1, z_values[0][y + 1]), (0, y, z_values[0][y]))
        triangle2 = ((0, y, thickness_frame), (0, y + 1, thickness_frame), (0, y + 1, z_values[0][y + 1]))
        triangles.append(triangle1)
        triangles.append(triangle2)
        # Right 
        triangle1 = ((w - 1, y, thickness_frame), (w - 1, y + 1, z_values[w - 1][y + 1]), (w - 1, y + 1, thickness_frame))
        triangle2 = ((w - 1, y, thickness_frame), (w - 1, y, z_values[w - 1][y]), (w - 1, y + 1, z_values[w - 1][y + 1]))
        triangles.append(triangle1)
        triangles.append(triangle2)


    # print(len(triangles))
    # The total number of triangles is 4 * w * h - 4
    # print(triangles)



    # 2. Convert the list to a NumPy-array in the form of (number of triangles, 3, 3)
    vectors = np.array(triangles, dtype=np.float32)

    # 3. Create the STL-object in the correct size
    model = mesh.Mesh(np.zeros(vectors.shape[0], dtype=mesh.Mesh.dtype))

    # 4. Add triangle cooridnates in the model
    model.vectors = vectors

    model.vectors /= resolution  # Adjust for resolution

    # 5. (Optional) Check properties before print
    volume, point_of_mass, _ = model.get_mass_properties()
    print(f"Number of triangles: {len(model.vectors)}")
    print(f"Calculated volume:  {volume:.2f} mm³")  

    # 6. Save to file  
    model.save(output)
    print(f"Saved '{output}'")


    # Debug:
    # with open("triangles.json", "w") as f:
    #   json.dump(triangles, f)


def show_side_by_side(original: Image.Image, processed: Image.Image) -> None:
    width, height = 500, 500
    img1 = original.convert("L")
    img2 = processed.convert("L")
    w1, h1 = img1.size
    w2, h2 = img2.size
    r1 = w1 / h1
    r2 = w2 / h2

    if r1 > 1:
        img1 = img1.resize((width, int(height / r1)), Image.Resampling.NEAREST)
    else:
        img1 = img1.resize((int(width * r1), height), Image.Resampling.NEAREST)

    if r2 > 1:
        img2 = img2.resize((width, int(height / r2)), Image.Resampling.NEAREST)
    else:
        img2 = img2.resize((int(width * r2), height), Image.Resampling.NEAREST)

    combined = Image.new("L", (width * 2, height))
    w1, h1 = img1.size
    w2, h2 = img2.size
    combined.paste(img1, (int((width - w1) / 2), int((height - h1) / 2)))
    combined.paste(img2, (width + int((width - w2) / 2), int((height - h2) / 2)))
    combined.show(title="Original and processed images")


def main():
    try:
        typer.run(generate)
    except Exception as e:
        print(f"An error occurred: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
