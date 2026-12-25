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


class Orientation(str, Enum):
    landscape = 'landscape'
    portrait = 'portrait'

def generate(
    image: Path = typer.Argument(..., exists=True, file_okay=True, dir_okay=False, readable=True, help='Path to image file'),
    output: Path | None = typer.Option(None, '--output', '-o', dir_okay=False, writable=True, help='(Path and) name on generated stl-file. Default: <image_name>.stl in current folder.'),
    levels: int = typer.Option(9, '--levels', '-l', help='Number of grayscale levels of print'),
    orientation: Orientation = typer.Option(Orientation.landscape, '--orientation', '-o', help='Orientation of photo (landscape|portrait)'),
    ):
    """Create 3D-printable lithophane stl-file from image. 
    Image must be in aspect-ratio 16:9 (or is cropped).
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
    if levels < 5:
        print(f"Too few grayscale-levels given ({levels})")
        return
    if levels > 20:
        print(f"Too many grayscale-levels given ({levels})")
        return

    # Calculate dimensions
    width, height = 208, 117  # Set width and height of printed lithophane, in millimeters (16:9)
    if orientation == Orientation.portrait:
        width, height = height, width
    aspect_ratio = width / height
    resolution = 2  # Resolution is points per mm
    w, h = width * resolution, height * resolution  # Width and height in grid points (pixels in image)
    frame_width = 5  # Width of frame in mm
    m = frame_width * resolution  # Width of frame in points

    thickness_min, thickness_max = 0.4, 2.2  # Minimum and maximum thickness of 3D print in mm
    thickness_max = thickness_min + (levels - 1) * 0.2
    thickness_frame = 5.0
    thickness_min *= resolution  # Compensate for resolution
    thickness_max *= resolution
    thickness_frame *= resolution


    print(f"Skapar '{output.resolve()}' från '{image.resolve()}' with {levels} levels of grayscale (thickness: 0.4-{0.2 + levels * 0.2}mm).")

    ## Import and process image

    # 1. Öppna bilden
    img = Image.open(image)

    def crop_to_aspect_ratio(img, target_ratio=aspect_ratio):
        width, height = img.size
        current_ratio = width / height

        if abs(current_ratio - target_ratio) < 0.01:
            return img  # Redan rätt format!

        if current_ratio > target_ratio:
            # Bilden är för bred -> kapa på sidorna
            new_width = int(height * target_ratio)
            left = (width - new_width) // 2
            box = (left, 0, left + new_width, height)
        else:
            # Bilden är för hög -> kapa uppe och nere
            new_height = int(width / target_ratio)
            top = (height - new_height) // 2
            box = (0, top, width, top + new_height)

        print(f"Info: Beskar bilden från {width}x{height} till {box[2]-box[0]}x{box[3]-box[1]}")
        return img.crop(box)

    img = crop_to_aspect_ratio(img, aspect_ratio)


    # 2. Konvertera till gråskala ("L" = Luminance, värden 0 till 255)
    img = img.convert("L")

    if input("Förhandsgranska bilden efter beskärning till rätt format? (J/N)").strip() in 'JjYy':
        img.show()
        if input("Fortsätta? (J/N)").strip() not in 'JjYy':
            return


    # 3. Skala ner bilden med bibehållna proportioner (t.ex. max 200x200 pixlar)
    # Resampling.LANCZOS ger skarpast resultat vid nedskalning
    img.thumbnail((w, h), Image.Resampling.LANCZOS)

    # (Valfritt) Öka kontrasten automatiskt så bilden blir tydligare i plast
    img = ImageOps.autocontrast(img, cutoff=2)

    # (Valfritt) Spegelvänd vertikalt eftersom y=0 i bilder är högst upp,
    # medan y=0 i 3D-koordinatsystem oftast är längst ner
    img = ImageOps.flip(img)

    # 4. Läs ut storlek och pixelvärden
    w_, h_ = img.size
    print(f"Bildens nya mått: {w_} x {h_} pixlar")

    # # Hämta enskilt pixelvärde (0 = kolsvart, 255 = kritvitt)
    # pixel_varde = img.getpixel((10, 20))  # (x, y)
    # print(f"Ljusstyrka på (10, 20): {pixel_varde}")

    # Skapa en matris på formen (rad, kolumn)
    # pixel_matris = np.array(img)
    # value = pixel_matris[y, x]

    # Find min and max values in image to normalize values
    z_min, z_max = 255, 0
    for y in range(h):
        for x in range(w):
            value = img.getpixel((x, y))
            z_min = min(z_min, value)
            z_max = max(z_max, value)

    # Beräkna alla z-värden för varje pixel
    #z_matris = thickness_min + (1 - pixel_matris / 255.0) * (thickness_max - thickness_min)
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



    # 2. Konvertera listan till en NumPy-array med formen (antal_trianglar, 3, 3)
    vectors = np.array(triangles, dtype=np.float32)

    # 3. Skapa STL-objektet med rätt storlek
    model = mesh.Mesh(np.zeros(vectors.shape[0], dtype=mesh.Mesh.dtype))

    # 4. Lägg in dina triangelkoordinater i modellen
    model.vectors = vectors

    model.vectors /= resolution  # Adjust for resolution

    # 5. (Valfritt) Kontrollera egenskaper inför utskrift
    volym, tyngdpunkt, _ = model.get_mass_properties()
    print(f"Antal trianglar: {len(model.vectors)}")
    print(f"Beräknad volym:  {volym:.2f} mm³")  

    # 6. Spara till fil
    model.save(output)
    print(f"Sparade '{output}'")



    with open("triangles.json", "w") as f:
      json.dump(triangles, f)



def main():
    try:
        typer.run(generate)
    except Exception as e:
        print(f"Ett fel inträffade: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
