from time import process_time_ns

import openslide
import os
import cv2
from PIL import Image
import numpy as np
import matplotlib.pyplot as plt

def debug_tiling(slide, boundary_info, tile_size=512, level=1, max_tiles_to_show=12):
    """
    Extract and visualize all tiles to see what's being extracted.

    Args:
        slide: OpenSlide object
        boundary_info: Dictionary from find_tissue_boundary()
        tile_size: Size of tiles
        level: Pyramid level
        max_tiles_to_show: Maximum number of tiles to display (for screen space)
    """
    # Convert boundary coordinates from Level 2 to Level 1
    scale_factor = slide.level_downsamples[2] / slide.level_downsamples[level]

    min_x_L1 = int(boundary_info['min_x'] * scale_factor)
    max_x_L1 = int(boundary_info['max_x'] * scale_factor)
    min_y_L1 = int(boundary_info['min_y'] * scale_factor)
    max_y_L1 = int(boundary_info['max_y'] * scale_factor)

    print(f"=== Tile Debug Info ===")
    print(f"Scale factor: {scale_factor}")
    print(f"Boundary at Level {level}: x={min_x_L1}-{max_x_L1}, y={min_y_L1}-{max_y_L1}")

    # Calculate how many tiles fit
    tiles_x = (max_x_L1 - min_x_L1) // tile_size
    tiles_y = (max_y_L1 - min_y_L1) // tile_size
    total_tiles = tiles_x * tiles_y

    print(f"Total tiles that will be extracted: {tiles_x} x {tiles_y} = {total_tiles}")

    # Extract all tiles
    all_tiles = []
    tile_info = []

    for i in range(tiles_x):
        for j in range(tiles_y):
            # Calculate tile coordinates
            x = min_x_L1 + (i * tile_size)
            y = min_y_L1 + (j * tile_size)

            # Extract tile
            tile = slide.read_region((x, y), level, (tile_size, tile_size))
            tile_rgb = tile.convert('RGB')

            # Calculate tissue percentage
            tissue_percentage = calculate_tile_tissue_percentage(tile_rgb, tuning_value=235)

            all_tiles.append(tile_rgb)
            tile_info.append({
                'position': (i, j),
                'coordinates': (x, y),
                'tissue_percentage': tissue_percentage
            })

    # Display tiles (limit to max_tiles_to_show for screen space)
    tiles_to_show = min(len(all_tiles), max_tiles_to_show)
    cols = 4
    rows = (tiles_to_show + cols - 1) // cols

    fig, axes = plt.subplots(rows, cols, figsize=(16, 4 * rows))
    if rows == 1:
        axes = axes.reshape(1, -1)

    for idx in range(tiles_to_show):
        row = idx // cols
        col = idx % cols

        axes[row, col].imshow(all_tiles[idx])
        info = tile_info[idx]
        axes[row, col].set_title(
            f"Tile {info['position']}\n{info['tissue_percentage']:.1f}% tissue\nCoords: {info['coordinates']}")
        axes[row, col].axis('off')

    # Hide empty subplots
    for idx in range(tiles_to_show, rows * cols):
        row = idx // cols
        col = idx % cols
        axes[row, col].axis('off')

    plt.tight_layout()
    plt.show()

    # Print summary statistics
    percentages = [info['tissue_percentage'] for info in tile_info]
    print(f"\n=== Tissue Percentage Summary ===")
    print(f"Min: {min(percentages):.1f}%")
    print(f"Max: {max(percentages):.1f}%")
    print(f"Mean: {np.mean(percentages):.1f}%")
    print(f"Tiles with >10% tissue: {sum(1 for p in percentages if p > 10)}/{len(percentages)}")
    print(f"Tiles with >40% tissue: {sum(1 for p in percentages if p > 40)}/{len(percentages)}")

    return all_tiles, tile_info

def debug_tile_coordinates(slide, boundary_info, tile_size=512, level=1):
    """
    Print the tile coordinates that will be generated for a given slide and boundary.
    :param slide: OpenSlide object
    :param boundary_info: Dictionary from find_tissue_boundary() with min_x, max_x, min_y, max_y keys
    :param tile_size: Size of each tile in pixels. Default is 512
    :param level: Pyramid level to generate coordinates for. Default is 1
    """

    scale_factor = slide.level_downsamples[2] / slide.level_downsamples[level]

    min_x_L1 = int(boundary_info['min_x'] * scale_factor)
    max_x_L1 = int(boundary_info['max_x'] * scale_factor)
    min_y_L1 = int(boundary_info['min_y'] * scale_factor)
    max_y_L1 = int(boundary_info['max_y'] * scale_factor)

    tiles_x = (max_x_L1 - min_x_L1) // tile_size
    tiles_y = (max_y_L1 - min_y_L1) // tile_size

    print(f"Boundary: x={min_x_L1} to {max_x_L1}, y={min_y_L1} to {max_y_L1}")
    print(f"Tiles: {tiles_x} x {tiles_y}")
    print(f"Tile coordinates:")

    for i in range(min(tiles_x, 3)):  # Show first 3x3
        for j in range(min(tiles_y, 3)):
            x = min_x_L1 + (i * tile_size)
            y = min_y_L1 + (j * tile_size)
            print(f"  Tile ({i},{j}): ({x}, {y}) to ({x + tile_size}, {y + tile_size})")

def debug_actual_extraction(slide, boundary_info, tile_size=512, level=1):
    """
    Step through the tile extraction process and print intermediate values for debugging.
    Shows original boundary coordinates, the scale factor applied, the scaled coordinates,
    and sample pixel values from the first extracted tiles.
    :param slide: OpenSlide object
    :param boundary_info: Dictionary from find_tissue_boundary() with min_x, max_x, min_y, max_y keys
    :param tile_size: Size of each tile in pixels. Default is 512
    :param level: Pyramid level to extract tiles at. Default is 1
    """

    # Step 1: Show original boundary (Level 2)
    print(f"Original boundary (Level 2):")
    print(f"  X: {boundary_info['min_x']} to {boundary_info['max_x']}")
    print(f"  Y: {boundary_info['min_y']} to {boundary_info['max_y']}")

    # Step 2: Show scaling calculation
    scale_factor = slide.level_downsamples[2] / slide.level_downsamples[level]
    print(f"\nScale factor: {slide.level_downsamples[2]} / {slide.level_downsamples[level]} = {scale_factor}")

    # Step 3: Show scaled coordinates
    min_x_L1 = int(boundary_info['min_x'] * scale_factor)
    max_x_L1 = int(boundary_info['max_x'] * scale_factor)
    min_y_L1 = int(boundary_info['min_y'] * scale_factor)
    max_y_L1 = int(boundary_info['max_y'] * scale_factor)

    print(f"\nScaled boundary (Level 1):")
    print(f"  X: {min_x_L1} to {max_x_L1}")
    print(f"  Y: {min_y_L1} to {max_y_L1}")

    # Step 4: Extract and compare first few tiles
    print(f"\nExtracting first 3 tiles:")

    for i in range(2):
        for j in range(2):
            if i * 2 + j >= 3:
                break

            x = min_x_L1 + (i * tile_size)
            y = min_y_L1 + (j * tile_size)

            print(f"\nTile ({i},{j}):")
            print(f"  Coordinates: ({x}, {y})")
            print(f"  Reading from: slide.read_region(({x}, {y}), {level}, ({tile_size}, {tile_size}))")

            # Extract tile
            tile = slide.read_region((x, y), level, (tile_size, tile_size))
            tile_rgb = tile.convert('RGB')

            # Sample a few pixels to see if they're different
            sample_pixels = np.array(tile_rgb)[100:105, 100:105]  # 5x5 sample
            print(f"  Sample pixels (RGB): {sample_pixels[0, 0]}")