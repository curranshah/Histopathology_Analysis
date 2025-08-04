from time import process_time_ns

import openslide
import os
import cv2
from PIL import Image
import numpy as np
import matplotlib.pyplot as plt

def load_slide(slide_path):
    """
    Load whole slide .svs image
    :param slide_path: File path to slide image
    :return: Slide if path is valid else None
    """
    try:
        slide = openslide.OpenSlide(slide_path)
        return slide
    except Exception as e:
        print(f" Error opening slide: {e}")
        return None

def get_slide_properties(slide, return_properties=False):
    """
    Get basic slide properties including dimensions and downsamples for each level, and print them out
    :param slide: Openslide object
    :param return_properties: Boolean value for whether the slide property information (levels are keys
    and dimensions and downsamples are values as a list)
    :return: Dictionary of properties for each level if return_properties is True.  None if return_properties
    is False
    """
    if slide is None:
        print("No slide provided")
        return None

    property_dict = {}
    print("=== Slide Properties ===")
    for level in range(slide.level_count):
        dimensions = slide.level_dimensions[level]
        downsample = slide.level_downsamples[level]

        property_dict[level] = [dimensions, downsample]
        print(f"Level {level}: {dimensions} (downsample: {downsample:.1f}x)")

    print(f"\nMagnification info:")
    try:
        objective_power = slide.properties.get('aperio.AppMag', 'Unknown')
        print(f"Objective power: {objective_power}")

        if objective_power != 'Unknown':
            property_dict['magnification'] = objective_power
    except:
        print("Magnification info not available")

    return property_dict if return_properties else None

def get_slide_channel_information(slide):
    # Extract tiny sample to check shape
    region = slide.read_region((0, 0), 2, (10, 10))
    region_array = np.array(region)
    # check number of channels for each pixel
    channel_num = region_array.shape[2]

    print(channel_num)

def detect_tissue_simple(slide_image, tuning_value=230):
    """
    Detect tissue versus background by using brightness thresholding
    :param image_rgb: Slide image with only RGB channels i.e. no alpha channel
    :return: Mask of the tissue region
    """

    # Load the level 2 ("thumbnail") image
    thumbnail = slide_image.read_region((0, 0), 2, slide_image.level_dimensions[2])

    # Convert image to rgb
    image_rgb = thumbnail.convert("RGB")

    image_array = np.array(image_rgb)

    # Grayscale the image
    gray = np.mean(image_array, axis=2)
    tissue_mask = gray < tuning_value  # Tissue should be darker than the white background.  This value might
    # need to be tuned

    tissue_percentage = (np.sum(tissue_mask) / tissue_mask.size) * 100
    print(np.sum(tissue_mask))
    print(tissue_mask.size)
    print(f"Tissue coverage: {tissue_percentage:.1f}%")
    return thumbnail, tissue_mask

def plot_thumbnail_and_mask(thumbnail, tissue_mask):
    """
    Plot a 1x2 image of the thumbail image and the corresponding tissue mask
    :param thumbnail: The thumbnail image (calculated from detect_tissue_simple)
    :param tissue_mask: The tissue mask image (calculated from detect_tissue_simple)
    :return: None
    """
    fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(10, 5))
    axes[0].imshow(thumbnail)
    axes[0].set_title('Original')
    axes[1].imshow(tissue_mask, cmap='gray')
    axes[1].set_title('Tissue Mask')
    plt.show()

def find_tissue_boundary(slide_image, tissue_mask, min_area=2000, plot_bounding_box=False):
    """
    Take a binary tissue mask and locate the tissue boundary within the image

    :param slide_image: The corresponding slide image for the tissue_mask.  This will likely be the thumbnail
    image
    :param tissue_mask: A numpy array of the tissue mask with boolean values with True is tissue and
    False is background
    :param min_area: The minimum continuous pixel area to define a region of bulk tissue. Default is 2000
    :param plot_bounding_box: Boolean value on whether to plot a side by side plot of the slide image and
    the tissue mask with the bounding box
    :return: A dictionary with the coordinates for the bounding box
    """

    # Find all tissue pixel coordinates
    tissue_coordinates = np.where(tissue_mask)

    if len(tissue_coordinates[0]) == 0:
        print("No tissue found in mask")
        return None

    # Convert boolean mask to uint8 for OpenCV
    mask_uint8 = tissue_mask.astype(np.uint8) * 255

    # Find connected components (separate tissue pieces)
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(mask_uint8)

    print(f"Found {num_labels - 1} separate tissue regions")

    # Filter out small regions (background is label 0, so skip it)
    large_regions = []
    for i in range(1, num_labels):
        area = stats[i, cv2.CC_STAT_AREA]
        if area >= min_area:
            large_regions.append(i)
            print(f"  Region {i}: area = {area} pixels")

    if not large_regions:
        print("No large tissue regions found")
        return None

    # Create mask with only large regions
    main_tissue_mask = np.zeros_like(tissue_mask)
    for region_id in large_regions:
        main_tissue_mask[labels == region_id] = True

    # Find bounding box of filtered tissue
    tissue_coordinates = np.where(main_tissue_mask)

    # Get bounding box coordinates
    min_y = tissue_coordinates[0].min()
    max_y = tissue_coordinates[0].max()
    min_x = tissue_coordinates[1].min()
    max_x = tissue_coordinates[1].max()

    boundary_info = {
        'min_x': min_x,
        'max_x': max_x,
        'min_y': min_y,
        'max_y': max_y,
        'width': max_x - min_x,
        'height': max_y - min_y,
        'area': (max_x - min_x) * (max_y - min_y),
        'filtered_mask': main_tissue_mask,
        'num_large_regions': len(large_regions)
    }

    print(f"=== Tissue Boundary ===")
    print(f"X range: {min_x} to {max_x} (width: {boundary_info['width']})")
    print(f"Y range: {min_y} to {max_y} (height: {boundary_info['height']})")
    print(f"Bounding box area: {boundary_info['area']} pixels")

    if plot_bounding_box:
        # Visualize the boundary
        fig, axes = plt.subplots(1, 2, figsize=(15, 6))

        # Original thumbnail
        axes[0].imshow(slide_image.convert('RGB'))
        axes[0].set_title('Original Thumbnail')

        # Tissue mask with boundary box
        axes[1].imshow(main_tissue_mask, cmap='gray')

        # Draw bounding box
        from matplotlib.patches import Rectangle
        rect = Rectangle((boundary_info['min_x'], boundary_info['min_y']),
                         boundary_info['width'], boundary_info['height'],
                         linewidth=2, edgecolor='red', facecolor='none')
        axes[1].add_patch(rect)
        axes[1].set_title('Tissue Mask with Boundary')

        plt.tight_layout()
        plt.show()

    return boundary_info

def calculate_tile_tissue_percentage(tile_rgb, tuning_value=230):
    tile_image_array = np.array(tile_rgb)

    # Grayscale the image
    gray = np.mean(tile_image_array, axis=2)
    tissue_mask = gray < tuning_value

    tissue_percentage = (np.sum(tissue_mask) / tissue_mask.size) * 100
    print(f"Tile tissue coverage: {tissue_percentage:.1f}%")

    return tissue_percentage

def create_tiling(slide_image, boundary_info, tile_size=512, level=1, tissue_threshold=40):
    """
    Create tiles of specified size, level, and containing a certain percentage of tissue
    from the boundary_info and the slide_image
    :param slide_image: Original OpenSlide object
    :param boundary_info: dictionary containing the x,y coordinates of the bounding box (found in the
    find_tissue_boundary function)
    :param tile_size: The size of the individual tiles to create.  Default is 512x512
    :param level: The level at which to perform the tiling (0 is original image (1.0x) (largest and most
    detailed), 1 is downsampled
    4.0x, 2 is downsampled 8.0x. Default is level 1
    :param tissue_threshold: The percentage of the tile to be tissue for it to be kept.  Default is 40
    :return:
    """

    # Convert boundary coordinates from Level 2 to the specified level we want to tile at
    # (level 1) for initial purposes
    scale_factor = slide_image.level_downsamples[2] / slide_image.level_downsamples[level]

    # Convert boundary to target level coordinates by multiplying by scale factor
    min_x_level = int(boundary_info['min_x'] * scale_factor)
    max_x_level = int(boundary_info['max_x'] * scale_factor)
    min_y_level = int(boundary_info['min_y'] * scale_factor)
    max_y_level = int(boundary_info['max_y'] * scale_factor)

    # Calculate how many tiles fit in the boundary
    tiles_x = (max_x_level - min_x_level) // tile_size
    tiles_y = (max_y_level - min_y_level) // tile_size

    print(f"Maximum possible tiles: {tiles_x} x {tiles_y} = {tiles_x * tiles_y}")

    extracted_tiles_rgb = []
    extracted_tiles_info = []
    tiles_processed = 0
    tiles_kept = 0

    for i in range(tiles_x):
        for j in range(tiles_y):
            tiles_processed += 1

            # Calculate tile coordinates
            x = min_x_level + (i * tile_size)
            y = min_y_level + (j * tile_size)

            # Convert to Level 0 coordinates before extraction because level 0 is the references for
            # openslide.read_region (coordinates fed in are for the level 0 image)
            x_level_0 = int(x * slide_image.level_downsamples[level])
            y_level_0 = int(y * slide_image.level_downsamples[level])

            # Extract the tile using Level 0 coordinates
            tile = slide_image.read_region((x_level_0, y_level_0), level, (tile_size, tile_size))

            tile_rgb = tile.convert("RGB")

            tissue_percentage = calculate_tile_tissue_percentage(tile_rgb=tile_rgb, tuning_value=230)
            # print(tissue_percentage)

            if tissue_percentage >= tissue_threshold:
                tiles_kept += 1
                extracted_tiles_rgb.append(tile_rgb)
                tile_info = {
                    'tile_image': tile,
                    'coordinates': (x, y),
                    'coordinates_level_0': (x_level_0, y_level_0),
                    'level': level,
                    'tissue_percentage': tissue_percentage,
                    'tile_id': f"tile_{i}_{j}"
                }
                extracted_tiles_info.append(tile_info)

    print(f"\nExtraction complete:")
    print(f" Tiles processed: {tiles_processed}")
    print(f" Tiles kept: {tiles_kept}")
    print(f" Success rate: {(tiles_kept / tiles_processed) * 100:.1f}%")

    return extracted_tiles_rgb, extracted_tiles_info

def plot_tiling(tiles):
    # Show first few tiles
    if tiles:
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        for i, tile_info in enumerate(tiles[:6]):
            row = i // 3
            col = i % 3
            axes[row, col].imshow(tile_info['tile_image'])
            axes[row, col].set_title(f"{tile_info['tile_id']}\n{tile_info['tissue_percentage']:.1f}% tissue")
            axes[row, col].axis('off')
        plt.tight_layout()
        plt.show()

def reconstruct_tiles(tiles_info, max_tiles=None, grid_cols=4):
    """
    Reconstruct and visualize extracted tiles in a grid layout.
    Args:
        tiles_info: List of tile dictionaries from create_tiling()
        max_tiles: Maximum number of tiles to display (None = all)
        grid_cols: Number of columns in display grid
    Returns:
        None (displays plot)
    """
    if not tiles_info:
        print("No tiles to reconstruct")
        return
    # Limit tiles if specified
    tiles_to_show = tiles_info[:max_tiles] if max_tiles else tiles_info
    num_tiles = len(tiles_to_show)
    # Calculate grid dimensions
    cols = min(grid_cols, num_tiles)
    rows = (num_tiles + cols - 1) // cols
    # Create figure
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3, rows * 3))
    # Handle single row/column cases
    if rows == 1 and cols == 1:
        axes = [axes]
    elif rows == 1:
        axes = axes.reshape(1, -1)
    elif cols == 1:
        axes = axes.reshape(-1, 1)
    # Plot tiles
    for idx, tile_info in enumerate(tiles_to_show):
        row = idx // cols
        col = idx % cols
        # Get tile image
        tile_image = tile_info['tile_image']
        # Plot
        axes[row, col].imshow(tile_image)
        axes[row, col].set_title(
            f"{tile_info['tile_id']}\n"
            f"{tile_info['tissue_percentage']:.1f}% tissue"
        )
        axes[row, col].axis('off')
    # Hide empty subplots
    for idx in range(num_tiles, rows * cols):
        row = idx // cols
        col = idx % cols
        axes[row, col].axis('off')
    plt.suptitle(f'Reconstructed Tiles (showing {num_tiles} of {len(tiles_info)} total)')
    plt.tight_layout()
    plt.show()
    # Print summary
    print(f"=== Tile Summary ===")
    print(f"Total tiles: {len(tiles_info)}")
    print(f"Displayed: {num_tiles}")
    if tiles_info:
        tissue_percentages = [t['tissue_percentage'] for t in tiles_info]
        print(f"Tissue % range: {min(tissue_percentages):.1f}% - {max(tissue_percentages):.1f}%")
        print(f"Average tissue: {np.mean(tissue_percentages):.1f}%")

def reconstruct_spatial_grid(tiles_info, tile_size=512):
    """
    Reconstruct tiles in their original spatial arrangement.
    Args:
        tiles_info: List of tile dictionaries from create_tiling()
        tile_size: Size of each tile for proper spacing
    Returns:
        None (displays plot)
    """
    if not tiles_info:
        print("No tiles to reconstruct")
        return
    # Extract grid positions from tile_id (format: "tile_i_j")
    grid_positions = []
    for tile_info in tiles_info:
        tile_id = tile_info['tile_id']
        # Parse "tile_i_j" format
        parts = tile_id.split('_')
        i, j = int(parts[1]), int(parts[2])
        grid_positions.append((i, j))
    max_i = max(pos[0] for pos in grid_positions)
    max_j = max(pos[1] for pos in grid_positions)
    # Create spatial plot
    fig, ax = plt.subplots(1, 1, figsize=(12, 10))
    # Plot each tile at its correct position
    for idx, tile_info in enumerate(tiles_info):
        tile_id = tile_info['tile_id']
        parts = tile_id.split('_')
        i, j = int(parts[1]), int(parts[2])
        tile_image = tile_info['tile_image']
        # Calculate position (note: j is row, i is column in image coordinates)
        x_pos = i * tile_size
        y_pos = j * tile_size
        # Display tile
        ax.imshow(tile_image, extent=[x_pos, x_pos + tile_size, y_pos + tile_size, y_pos])
        # Add tile ID as text
        ax.text(x_pos + tile_size // 2, y_pos + tile_size // 2,
                tile_info['tile_id'],
                ha='center', va='center',
                color='white', fontsize=8, weight='bold',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='black', alpha=0.7))
    ax.set_xlim(0, (max_i + 1) * tile_size)
    ax.set_ylim(0, (max_j + 1) * tile_size)
    ax.set_aspect('equal')
    ax.set_title('Spatial Reconstruction of Tiles')
    ax.set_xlabel('X coordinate')
    ax.set_ylabel('Y coordinate')
    plt.tight_layout()
    plt.show()

def debug(slide_image):

    # Test your function and examine the intermediate steps
    # thumbnail = slide_image.read_region((0, 0), 2, slide_image.level_dimensions[2])

    # Apply your function
    thumbnail, tissue_mask = detect_tissue_simple(slide_image)
    tissue_percentage = (np.sum(tissue_mask) / tissue_mask.size) * 100

    print(f"Tissue percentage: {tissue_percentage:.1f}%")

    # Now let's see what's happening step by step
    image_rgb = thumbnail.convert("RGB")
    image_array = np.array(image_rgb)
    gray = np.mean(image_array, axis=2)

    print(f"Grayscale statistics:")
    print(f"  Min brightness: {gray.min():.1f}")
    print(f"  Max brightness: {gray.max():.1f}")
    print(f"  Mean brightness: {gray.mean():.1f}")
    print(f"  Threshold used: 200")

    # Count pixels by brightness ranges
    very_dark = np.sum(gray < 100)
    dark = np.sum((gray >= 100) & (gray < 150))
    medium = np.sum((gray >= 150) & (gray < 200))
    bright = np.sum(gray >= 200)

    total_pixels = gray.size
    print(f"\nPixel distribution:")
    print(f"  Very dark (<100): {very_dark} ({(very_dark / total_pixels) * 100:.1f}%)")
    print(f"  Dark (100-150): {dark} ({(dark / total_pixels) * 100:.1f}%)")
    print(f"  Medium (150-200): {medium} ({(medium / total_pixels) * 100:.1f}%)")
    print(f"  Bright (>=200): {bright} ({(bright / total_pixels) * 100:.1f}%)")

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
    """Debug what coordinates are being generated for tiles."""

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
    """Debug the actual extraction process step by step."""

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
