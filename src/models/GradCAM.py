import cv2
import torch
import torch.nn.functional as F
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

class GradCAM:
    def __init__(self, model, target_layer):
        self.model = model
        self.target_layer = target_layer
        self.gradients = None
        self.activations = None

        target_layer.register_forward_hook(self.save_activation)
        target_layer.register_full_backward_hook(self.save_gradient)  # Changed to full backward hook

    def save_activation(self, module, input, output):
        self.activations = output.detach()

    def save_gradient(self, module, grad_input, grad_output):
        self.gradients = grad_output[0].detach()

    def generate_cam(self, input_tensor, target_feature_dim):
        # We need to get features before final FC layer
        # Forward through the model up to avgpool
        x = input_tensor
        for name, module in self.model.named_children():
            x = module(x)
            if name == 'avgpool':
                break

        # Flatten features
        features = torch.flatten(x, 1)  # Shape: [1, 2048]

        # Backward for specific feature dimension
        self.model.zero_grad()
        features[0, target_feature_dim].backward()

        # Generate CAM
        gradients = self.gradients[0]
        activations = self.activations[0]

        # Weight the activations by gradients
        weights = gradients.mean(dim=(1, 2))
        cam = torch.zeros(activations.shape[1:], device=activations.device)

        for i, w in enumerate(weights):
            cam += w * activations[i]

        # ReLU and normalize
        cam = F.relu(cam)
        if cam.max() > 0:
            cam = cam - cam.min()
            cam = cam / cam.max()

        return cam.cpu().numpy()


def visualize_gradcam(tile_path, feature_dim, gradcam, preprocess, device, save_path=None):
    """
    Generate and visualize Grad-CAM for a tile

    tile_path: Path to the tile image
    feature_dim: Which feature dimension to visualize
    gradcam: GradCAM object
    preprocess: Preprocessing transforms
    save_path: Optional path to save the visualization
    """
    # Load original image
    img = Image.open(tile_path).convert('RGB')
    img_array = np.array(img)

    # Preprocess for model
    img_tensor = preprocess(img).unsqueeze(0).to(device)

    # Generate CAM
    cam = gradcam.generate_cam(img_tensor, feature_dim)

    # Resize CAM to match original image size
    cam_resized = cv2.resize(cam, (img_array.shape[1], img_array.shape[0]))

    # Create heatmap
    heatmap = cv2.applyColorMap(np.uint8(255 * cam_resized), cv2.COLORMAP_JET)
    heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)

    # Overlay heatmap on original image
    overlay = heatmap * 0.4 + img_array * 0.6
    overlay = np.uint8(overlay)

    # Plot
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    axes[0].imshow(img_array)
    axes[0].set_title('Original Tile')
    axes[0].axis('off')

    im = axes[1].imshow(cam_resized, cmap='jet')
    axes[1].set_title(f'Grad-CAM Heatmap\nFeature Dim {feature_dim}')
    axes[1].axis('off')

    # Add colorbar to the heatmap
    cbar = plt.colorbar(im, ax=axes[1], fraction=0.046, pad=0.04)
    cbar.set_label('Relative Activation (0=min, 1=max)', rotation=270, labelpad=20)

    axes[2].imshow(overlay)
    axes[2].set_title('Overlay')
    axes[2].axis('off')

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')

    # plt.show()
    plt.close()